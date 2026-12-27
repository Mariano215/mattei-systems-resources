use heartbleed::{by_design, fixed, leaky};

/// Copies a message to the start of the buffer, like a read from the network, and gives its length.
fn receive(buffer: &mut [u8], message: &[u8]) -> usize {
    buffer[..message.len()].copy_from_slice(message);
    message.len()
}

fn show(who: &str, answer: Option<Vec<u8>>) {
    match answer {
        Some(payload) => println!("{who} gets: {}", String::from_utf8_lossy(&payload)),
        None => println!("{who} gets: nothing, the request is refused"),
    }
}

fn serve(name: &str, reply: fn(&[u8], usize) -> Option<Vec<u8>>) {
    println!("{name}");
    let mut buffer = [0u8; 64];
    let received = receive(&mut buffer, b"\x01\x00\x1auser=alice&pin=4921&ok=yes");
    show("  Alice", reply(&buffer, received));
    // The attacker sends 2 bytes and asks for 26 back.
    let received = receive(&mut buffer, b"\x01\x00\x1ahi");
    show("  The attacker", reply(&buffer, received));
}

fn main() {
    serve("leaky", leaky);
    serve("fixed", fixed);
    serve("by design", |buffer, received| by_design(&buffer[..received]));
}
