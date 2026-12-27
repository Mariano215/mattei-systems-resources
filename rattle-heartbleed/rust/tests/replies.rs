use heartbleed::{by_design, fixed, leaky};

type Reply = fn(&[u8], usize) -> Option<Vec<u8>>;

const ALL: [Reply; 3] = [leaky, fixed, |buffer, received| by_design(&buffer[..received])];

/// The tests that most people would write. All three versions pass, the leaky one too.
#[test]
fn usual_requests() {
    for reply in ALL {
        assert_eq!(reply(&[1, 0, 2, 7, 8, 9], 6), Some(vec![7, 8]));
        assert_eq!(reply(&[1, 0, 0], 3), Some(vec![]));
        assert_eq!(reply(&[2, 0, 0], 3), None);
        assert_eq!(reply(&[1, 0], 2), None);
        assert_eq!(reply(&[1, 255, 255, 7], 4), None);
    }
}

/// The attack that Rattle prints in step 2: 3 bytes arrive, they claim 1 more, and the buffer still holds an old one.
#[test]
fn old_bytes_stay_private() {
    let (buffer, received) = ([1, 0, 1, 99], 3);
    assert_eq!(leaky(&buffer, received), Some(vec![99]), "this version is meant to leak");
    assert_eq!(fixed(&buffer, received), None);
    assert_eq!(by_design(&buffer[..received]), None);
}
