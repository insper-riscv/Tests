//! O programa, sem `unsafe`.

#![forbid(unsafe_code)]

use core::ffi::CStr;

use freertos_threads::{Condvar, Mutex, print, spawn};
use matmul_kernel::{EXPECTED, Line, Matrix, N, checksum, fill, multiply_rows};

const THREADS: usize = 4;
const ROWS: usize = N / THREADS;

static ROWS_DONE: Mutex<usize> = Mutex::new(0);
static FINISHED: Condvar = Condvar::new();

/// Um bloco de linhas do produto, a partir da linha `first`.
fn work(first: usize) -> [[i32; N]; ROWS] {
    let mut a: Matrix = [[0; N]; N];
    let mut b: Matrix = [[0; N]; N];
    fill(&mut a, &mut b);
    let mut rows = [[0; N]; ROWS];
    multiply_rows(&a, &b, first, &mut rows); // [traced]
    *ROWS_DONE.lock() += ROWS;
    FINISHED.notify_all();
    rows
}

/// Calcula o produto nas threads e confere o resumo.
pub(crate) fn run() -> bool {
    let handles: [_; THREADS] = core::array::from_fn(|id| spawn(move || work(id * ROWS)));
    let mut done = ROWS_DONE.lock();
    while handles.iter().all(Result::is_ok) && *done < N {
        done = FINISHED.wait(done);
    }
    drop(done);
    let mut c: Matrix = [[0; N]; N];
    let mut joined = 0;
    for (handle, target) in handles.into_iter().zip(c.chunks_mut(ROWS)) {
        if let Ok(rows) = handle.and_then(|thread| thread.join()) {
            target.copy_from_slice(&rows);
            joined += 1;
        }
    }
    let hash = checksum(&c);
    if let Ok(text) = CStr::from_bytes_until_nul(Line::new(hash).as_bytes()) {
        print(text);
    }
    joined == THREADS && hash == EXPECTED
}
