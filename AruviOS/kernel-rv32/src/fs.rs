//! AruviOS in-memory (RAM disk) filesystem.
//!
//! A flat, fixed-capacity filesystem that needs no heap and no backing store —
//! files live in kernel `.bss` and reset on reboot. Sized to stay comfortably
//! within the 128 KB FPGA target. This is the DOS-style "drive" the shell's
//! file commands operate on.

use core::cell::UnsafeCell;

pub const MAX_FILES: usize = 16; // directory entries
pub const MAX_NAME: usize = 16; // bytes, incl. no terminator
pub const MAX_SIZE: usize = 512; // bytes per file

/// Result of a filesystem operation, so the shell can print a clear message.
pub enum FsError {
    NotFound,
    Exists,
    NoSpace,   // directory full
    TooLarge,  // content exceeds MAX_SIZE
    NameTooLong,
}

struct File {
    used: bool,
    name: [u8; MAX_NAME],
    name_len: usize,
    data: [u8; MAX_SIZE],
    len: usize,
}

impl File {
    const EMPTY: File = File {
        used: false,
        name: [0; MAX_NAME],
        name_len: 0,
        data: [0; MAX_SIZE],
        len: 0,
    };

    fn name_matches(&self, name: &[u8]) -> bool {
        self.used && self.name_len == name.len() && &self.name[..self.name_len] == name
    }
}

pub struct FileSystem {
    files: [File; MAX_FILES],
}

impl FileSystem {
    const fn new() -> Self {
        FileSystem {
            files: [const { File::EMPTY }; MAX_FILES],
        }
    }

    fn index_of(&self, name: &[u8]) -> Option<usize> {
        self.files.iter().position(|f| f.name_matches(name))
    }

    fn free_slot(&self) -> Option<usize> {
        self.files.iter().position(|f| !f.used)
    }

    /// Create a new file or overwrite an existing one with `data`.
    pub fn write(&mut self, name: &[u8], data: &[u8]) -> Result<(), FsError> {
        if name.is_empty() || name.len() > MAX_NAME {
            return Err(FsError::NameTooLong);
        }
        if data.len() > MAX_SIZE {
            return Err(FsError::TooLarge);
        }
        let idx = match self.index_of(name) {
            Some(i) => i,
            None => self.free_slot().ok_or(FsError::NoSpace)?,
        };
        let f = &mut self.files[idx];
        f.used = true;
        f.name[..name.len()].copy_from_slice(name);
        f.name_len = name.len();
        f.data[..data.len()].copy_from_slice(data);
        f.len = data.len();
        Ok(())
    }

    /// Append `data` to an existing file (creating it if absent).
    pub fn append(&mut self, name: &[u8], data: &[u8]) -> Result<(), FsError> {
        match self.index_of(name) {
            None => self.write(name, data),
            Some(idx) => {
                let f = &mut self.files[idx];
                if f.len + data.len() > MAX_SIZE {
                    return Err(FsError::TooLarge);
                }
                f.data[f.len..f.len + data.len()].copy_from_slice(data);
                f.len += data.len();
                Ok(())
            }
        }
    }

    /// Read a file's contents.
    pub fn read(&self, name: &[u8]) -> Option<&[u8]> {
        self.index_of(name).map(|i| &self.files[i].data[..self.files[i].len])
    }

    pub fn delete(&mut self, name: &[u8]) -> Result<(), FsError> {
        let idx = self.index_of(name).ok_or(FsError::NotFound)?;
        self.files[idx].used = false;
        self.files[idx].name_len = 0;
        self.files[idx].len = 0;
        Ok(())
    }

    pub fn copy(&mut self, src: &[u8], dst: &[u8]) -> Result<(), FsError> {
        let idx = self.index_of(src).ok_or(FsError::NotFound)?;
        // Snapshot the source into a temp buffer (avoid aliasing self borrow).
        let mut tmp = [0u8; MAX_SIZE];
        let len = self.files[idx].len;
        tmp[..len].copy_from_slice(&self.files[idx].data[..len]);
        self.write(dst, &tmp[..len])
    }

    pub fn rename(&mut self, old: &[u8], new: &[u8]) -> Result<(), FsError> {
        if new.is_empty() || new.len() > MAX_NAME {
            return Err(FsError::NameTooLong);
        }
        if self.index_of(new).is_some() {
            return Err(FsError::Exists);
        }
        let idx = self.index_of(old).ok_or(FsError::NotFound)?;
        let f = &mut self.files[idx];
        f.name[..new.len()].copy_from_slice(new);
        f.name_len = new.len();
        Ok(())
    }

    /// Visit every used file as (name, length). Used by `dir`.
    pub fn for_each<F: FnMut(&[u8], usize)>(&self, mut cb: F) {
        for f in self.files.iter().filter(|f| f.used) {
            cb(&f.name[..f.name_len], f.len);
        }
    }

    /// (used files, total bytes stored, capacity in files).
    pub fn stats(&self) -> (usize, usize, usize) {
        let used = self.files.iter().filter(|f| f.used).count();
        let bytes = self.files.iter().filter(|f| f.used).map(|f| f.len).sum();
        (used, bytes, MAX_FILES)
    }
}

// ─── Single global instance ─────────────────────────────────────────────────
// The kernel is single-hart and cooperatively scheduled, so a single mutable
// global guarded by an UnsafeCell (no locking) is sound here.
struct Global(UnsafeCell<FileSystem>);
unsafe impl Sync for Global {}
static FS: Global = Global(UnsafeCell::new(FileSystem::new()));

/// Access the global filesystem.
#[allow(clippy::mut_from_ref)]
pub fn fs() -> &'static mut FileSystem {
    unsafe { &mut *FS.0.get() }
}
