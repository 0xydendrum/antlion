use toy::{clamp, total};

#[test]
fn clamp_inside() {
    assert_eq!(clamp(5, 0, 10), 5);
}

#[test]
fn clamp_low() {
    assert_eq!(clamp(-3, 0, 10), 0);
}

#[test]
fn clamp_high() {
    assert_eq!(clamp(15, 0, 10), 10);
}

#[test]
fn total_basic() {
    assert_eq!(total(&[1, 2, 3], 10), 6);
}

#[test]
fn total_clipped() {
    assert_eq!(total(&[-5, 20, 3], 10), 13);
}

#[test]
fn total_empty() {
    assert_eq!(total(&[], 10), 0);
}
