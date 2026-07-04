//! Demonstrations tying together the AruviOS kernel features: cooperative
//! multitasking and terminal graphics.

use crate::{gfx, task, uart};

// ─── Cooperative multitasking demo ──────────────────────────────────────────
// Three tasks print their own letter and yield; the interleaved output
// (A B C A B C …) shows the round-robin scheduler in action.

fn spin_print(ch: u8, rounds: usize) {
    for _ in 0..rounds {
        uart::putc(ch);
        uart::putc(b' ');
        gfx::delay(200_000); // pretend to do a little work
        task::yield_now();
    }
}

fn task_a() {
    spin_print(b'A', 8);
}
fn task_b() {
    spin_print(b'B', 8);
}
fn task_c() {
    spin_print(b'C', 8);
}

pub fn demo_tasks() {
    uart::puts("Running 3 cooperative tasks (round-robin):\n");
    task::run_tasks(&[task_a, task_b, task_c]);
    uart::puts("\nall tasks finished\n");
}

// ─── Graphics animation demo ────────────────────────────────────────────────
// A box, two "balls" (circles) joined by a line, bouncing around — redrawn each
// frame with the cursor homed. Exercises the line + circle primitives.

pub fn demo_anim(frames: u32) {
    let w = gfx::W as i32;
    let h = gfx::H as i32;
    let (mut x1, mut y1, mut vx1, mut vy1) = (8i32, 5i32, 2i32, 1i32);
    let (mut x2, mut y2, mut vx2, mut vy2) = (48i32, 17i32, -1i32, -1i32);

    gfx::begin_screen();
    for _ in 0..frames {
        gfx::clear(b' ');
        gfx::rect(0, 0, w - 1, h - 1, b'#');
        gfx::line(x1, y1, x2, y2, b'.'); // tether between the balls
        gfx::circle(x1, y1, 3, b'O');
        gfx::circle(x2, y2, 2, b'*');
        gfx::render();

        x1 += vx1;
        y1 += vy1;
        if x1 <= 4 || x1 >= w - 5 {
            vx1 = -vx1;
        }
        if y1 <= 4 || y1 >= h - 5 {
            vy1 = -vy1;
        }
        x2 += vx2;
        y2 += vy2;
        if x2 <= 3 || x2 >= w - 4 {
            vx2 = -vx2;
        }
        if y2 <= 3 || y2 >= h - 4 {
            vy2 = -vy2;
        }
        gfx::delay(300_000);
    }
    gfx::end_screen();
    uart::puts("animation done\n");
}
