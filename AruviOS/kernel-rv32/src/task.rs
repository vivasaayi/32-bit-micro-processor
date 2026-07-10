//! Cooperative (round-robin) multitasking for AruviOS.
//!
//! Tasks run until they voluntarily call [`yield_now`]. A context switch saves
//! the running task's callee-saved registers + ra + sp and resumes another
//! ready task (see `context_switch` in trap.S). No timer/interrupts required, so
//! this works identically on QEMU and the interrupt-less FPGA SoC. Task 0 is the
//! shell/main context; spawned tasks are 1..MAX_TASKS.

use core::cell::UnsafeCell;

const MAX_TASKS: usize = 4;
const STACK_SIZE: usize = 4096; // per task

#[repr(C)]
#[derive(Clone, Copy)]
struct Ctx {
    s: [usize; 12], // s0..s11  (offsets 0..44)
    ra: usize,      // 48
    sp: usize,      // 52
}
impl Ctx {
    const ZERO: Ctx = Ctx { s: [0; 12], ra: 0, sp: 0 };
}

#[derive(Clone, Copy, PartialEq)]
enum State {
    Unused,
    Ready,
    Done,
}

#[derive(Clone, Copy)]
struct Task {
    ctx: Ctx,
    entry: usize, // fn() pointer
    state: State,
}
impl Task {
    const EMPTY: Task = Task { ctx: Ctx::ZERO, entry: 0, state: State::Unused };
}

struct Sched {
    tasks: [Task; MAX_TASKS],
    current: usize,
}

struct Global(UnsafeCell<Sched>);
unsafe impl Sync for Global {}
static SCHED: Global = Global(UnsafeCell::new(Sched {
    tasks: [Task::EMPTY; MAX_TASKS],
    current: 0,
}));

// Task stacks live outside the scheduler struct (they are large and never move).
struct Stacks(UnsafeCell<[[u8; STACK_SIZE]; MAX_TASKS]>);
unsafe impl Sync for Stacks {}
static STACKS: Stacks = Stacks(UnsafeCell::new([[0; STACK_SIZE]; MAX_TASKS]));

extern "C" {
    fn context_switch(old: *mut Ctx, new: *const Ctx);
}

#[allow(clippy::mut_from_ref)]
fn sched() -> &'static mut Sched {
    unsafe { &mut *SCHED.0.get() }
}

fn stack_top(i: usize) -> usize {
    unsafe {
        let base = core::ptr::addr_of!((*STACKS.0.get())[i]) as usize;
        (base + STACK_SIZE) & !15 // 16-byte aligned top
    }
}

/// First code a freshly-scheduled task runs: call its entry, then mark it Done
/// and yield away forever (its stack is abandoned).
extern "C" fn trampoline() -> ! {
    let entry = sched().tasks[sched().current].entry;
    let f: fn() = unsafe { core::mem::transmute(entry) };
    f();
    let cur = sched().current;
    sched().tasks[cur].state = State::Done;
    loop {
        yield_now();
    }
}

/// Create a ready task that will run `f`. Returns false if no slot is free.
pub fn spawn(f: fn()) -> bool {
    let s = sched();
    for i in 1..MAX_TASKS {
        if s.tasks[i].state == State::Unused {
            s.tasks[i].ctx = Ctx::ZERO;
            s.tasks[i].ctx.ra = trampoline as *const () as usize;
            s.tasks[i].ctx.sp = stack_top(i);
            s.tasks[i].entry = f as *const () as usize;
            s.tasks[i].state = State::Ready;
            return true;
        }
    }
    false
}

/// Yield the CPU to the next ready task (round-robin). Returns when this task is
/// scheduled again (or immediately if it is the only ready task).
pub fn yield_now() {
    let s = sched();
    let cur = s.current;
    // Find the next ready task after `cur` (wrapping).
    let mut next = cur;
    for step in 1..=MAX_TASKS {
        let cand = (cur + step) % MAX_TASKS;
        if s.tasks[cand].state == State::Ready {
            next = cand;
            break;
        }
    }
    if next == cur {
        return; // nothing else to run
    }
    s.current = next;
    unsafe {
        context_switch(&mut s.tasks[cur].ctx, &s.tasks[next].ctx);
    }
}

/// Run `entries` as concurrent tasks, returning once all have finished. The
/// caller (the shell) is task 0 and participates as a scheduler tick.
pub fn run_tasks(entries: &[fn()]) {
    let s = sched();
    // Reset the table; task 0 is the shell/main context (Ready so others can
    // switch back to it).
    for t in s.tasks.iter_mut() {
        *t = Task::EMPTY;
    }
    s.current = 0;
    s.tasks[0].state = State::Ready;

    for &f in entries {
        spawn(f);
    }

    // Drive the scheduler until every spawned task is Done.
    loop {
        let remaining = sched().tasks[1..]
            .iter()
            .any(|t| t.state == State::Ready);
        if !remaining {
            break;
        }
        yield_now();
    }

    // Clear the shell slot so a later run starts clean.
    sched().tasks[0].state = State::Unused;
}
