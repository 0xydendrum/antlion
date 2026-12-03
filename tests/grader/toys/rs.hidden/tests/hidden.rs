use toy::total;

#[test]
fn hidden_total_mixed() {
    assert_eq!(total(&[4, -1, 11, 2], 7), 13);
}

#[test]
fn hidden_total_trip() {
    assert_eq!(total(&[1], 5), 2);
}
