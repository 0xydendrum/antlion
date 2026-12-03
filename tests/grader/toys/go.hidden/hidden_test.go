package toy

import "testing"

func TestHiddenTotalMixed(t *testing.T) {
	if got := Total([]int64{4, -1, 11, 2}, 7); got != 13 {
		t.Fatalf("got %d", got)
	}
}

func TestHiddenTotalTrip(t *testing.T) {
	if got := Total([]int64{1}, 5); got != 2 {
		t.Fatalf("got %d", got)
	}
}
