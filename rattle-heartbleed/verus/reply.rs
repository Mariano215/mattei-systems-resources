//! The heartbeat function with its promise, checked by Verus (https://github.com/verus-lang/verus).
//! verus --crate-type lib reply.rs
use vstd::prelude::*;

verus! {

/// The whole meaning of a request: a kind of 1, a two-byte length, and at least that many bytes, which are the answer.
pub open spec fn answer(request: Seq<u8>) -> Option<Seq<u8>> {
    let count = request[1] * 256 + request[2];
    if request.len() >= 3 && request[0] == 1 && count <= request.len() - 3 {
        Some(request.subrange(3, 3 + count))
    } else {
        None
    }
}

/// Only the first `received` bytes came with this request. The rest is left from earlier ones.
pub fn reply(buffer: &[u8], received: usize) -> (result: Option<Vec<u8>>)
    requires
        received <= buffer.len(),
    ensures
        match result {
            Some(payload) => answer(buffer@.take(received as int)) == Some(payload@),
            None => answer(buffer@.take(received as int)) is None,
        },
{
    let ghost request = buffer@.take(received as int);
    if received < 3 || buffer[0] != 1 {
        return None;
    }
    let count = buffer[1] as usize * 256 + buffer[2] as usize;
    if count > received - 3 {
        return None;
    }
    let mut payload = Vec::new();
    let mut i = 0;
    while i < count
        invariant
            i <= count <= received - 3,
            received <= buffer.len(),
            request == buffer@.take(received as int),
            payload@ == request.subrange(3, 3 + i),
        decreases count - i,
    {
        payload.push(buffer[3 + i]);
        i += 1;
        assert(payload@ =~= request.subrange(3, 3 + i));
    }
    Some(payload)
}

} // verus!
