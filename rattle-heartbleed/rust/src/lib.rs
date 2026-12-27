//! Heartbleed in safe Rust: the server reuses one buffer, so it can send back what an earlier customer left there.

/// Step 1: checks the claimed length against the buffer, not against what was received. It leaks.
pub fn leaky(buffer: &[u8], received: usize) -> Option<Vec<u8>> {
    if received < 3 || buffer[0] != 1 {
        return None;
    }
    let count = buffer[1] as usize * 256 + buffer[2] as usize;
    if count > buffer.len() - 3 {
        return None;
    }
    let mut payload = Vec::new();
    let mut i = 0;
    while i < count {
        payload.push(buffer[3 + i]);
        i += 1;
    }
    Some(payload)
}

/// Step 2: the right check. Only this comment says that `received` is what matters.
pub fn fixed(buffer: &[u8], received: usize) -> Option<Vec<u8>> {
    if received < 3 || buffer[0] != 1 {
        return None;
    }
    let count = buffer[1] as usize * 256 + buffer[2] as usize;
    if count > received - 3 {
        return None;
    }
    let mut payload = Vec::new();
    let mut i = 0;
    while i < count {
        payload.push(buffer[3 + i]);
        i += 1;
    }
    Some(payload)
}

/// The Rust habit: take only the bytes that arrived, so that there is nothing else to leak.
pub fn by_design(request: &[u8]) -> Option<Vec<u8>> {
    let [1, high, low, rest @ ..] = request else {
        return None;
    };
    let count = *high as usize * 256 + *low as usize;
    rest.get(..count).map(<[u8]>::to_vec)
}
