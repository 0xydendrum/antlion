package toy

import "testing"

func TestClamp(t *testing.T) {
	for name, c := range map[string][4]int64{"inside": {5, 0, 10, 5}, "low": {-3, 0, 10, 0}, "high": {15, 0, 10, 10}} {
		t.Run(name, func(t *testing.T) {
			if got := Clamp(c[0], c[1], c[2]); got != c[3] {
				t.Fatalf("got %d want %d", got, c[3])
			}
		})
	}
}

func TestTotal(t *testing.T) {
	t.Run("basic", func(t *testing.T) {
		if got := Total([]int64{1, 2, 3}, 10); got != 6 {
			t.Fatalf("got %d", got)
		}
	})
	t.Run("clipped", func(t *testing.T) {
		if got := Total([]int64{-5, 20, 3}, 10); got != 13 {
			t.Fatalf("got %d", got)
		}
	})
	t.Run("empty", func(t *testing.T) {
		if got := Total(nil, 10); got != 0 {
			t.Fatalf("got %d", got)
		}
	})
}
