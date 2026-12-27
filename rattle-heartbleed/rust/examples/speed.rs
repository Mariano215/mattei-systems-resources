//! Answers 20,000 heartbeats of 16 KiB. With the argument `by_design` it times that version.

use heartbleed::{by_design, fixed};
use std::hint::black_box;

fn main() {
    let mut buffer = vec![7u8; 16_387];
    buffer[0] = 1;
    buffer[1] = 64;
    buffer[2] = 0;
    let by_design_too = std::env::args().any(|word| word == "by_design");
    let mut sum = 0u64;
    for _ in 0..20_000u32 {
        let buffer = black_box(&buffer);
        let answer = if by_design_too { by_design(&buffer[..16_387]) } else { fixed(buffer, 16_387) };
        if let Some(payload) = answer {
            sum += black_box(payload).len() as u64;
        }
    }
    println!("{sum}");
}
