package main

import (
	"os"
	"strconv"
	"strings"
	"testing"
)

const portraitBandTop = 145 // top of the strip at 3 full-size rows (238 - 3*31): portraits/names sit above it

func pitchOf(l arenaGridLayout) int { return l.cell + l.gap }

// The strip must always fit the screen and never climb over the portraits.
func TestLayoutInvariants(t *testing.T) {
	for _, w := range []int{320, 427} {
		capacity := arenaGridCapacity(w)
		prevCell := 1 << 30
		prevMega := false
		for n := 1; n <= 5000; n++ {
			l := arenaGridFor(n, w)
			p := pitchOf(l)
			if l.cols < 1 || l.rows < 1 {
				t.Fatalf("w=%d n=%d: empty grid %dx%d", w, n, l.cols, l.rows)
			}
			gridW := l.cols*p - l.gap
			x := w/2 - gridW/2
			if x < 0 || x+gridW > w {
				t.Fatalf("w=%d n=%d: strip %d..%d is off the %d-wide screen", w, n, x, x+gridW, w)
			}
			top := arenaGridBottom - l.rows*p
			if l.mega {
				gridH := l.rows*p - l.gap
				if l.top < arenaMegaTop || l.top+gridH > arenaMegaBottom {
					t.Fatalf("w=%d n=%d: big grid %d..%d is outside the screen area %d..%d", w, n, l.top, l.top+gridH, arenaMegaTop, arenaMegaBottom)
				}
				if x < arenaMegaSide || x+gridW > w-arenaMegaSide {
					t.Fatalf("w=%d n=%d: big grid %d..%d covers the portrait columns", w, n, x, x+gridW)
				}
			} else if top < portraitBandTop {
				t.Fatalf("w=%d n=%d: strip top %d covers the portraits (limit %d), %dx%d cells of %d", w, n, top, portraitBandTop, l.cols, l.rows, l.cell)
			}
			if n <= capacity && l.cols*l.rows < n {
				t.Fatalf("w=%d n=%d: only %d cells for %d fighters", w, n, l.cols*l.rows, n)
			}
			if l.mega != prevMega {
				prevCell = 1 << 30
			}
			prevMega = l.mega
			if l.cell > prevCell {
				t.Fatalf("w=%d n=%d: cell grew from %d to %d as the roster grew", w, n, prevCell, l.cell)
			}
			prevCell = l.cell
		}
	}
}

// Full-size cells for small rosters, exactly as before (12 per row, up to 3 rows).
func TestSmallRostersUnchanged(t *testing.T) {
	cases := []struct{ n, cols, rows int }{{1, 1, 1}, {11, 11, 1}, {12, 12, 1}, {13, 12, 2}, {24, 12, 2}, {36, 12, 3}}
	for _, c := range cases {
		l := arenaGridFor(c.n, 427)
		if l.cell != 27 || l.gap != 4 || l.cols != c.cols || l.rows != c.rows {
			t.Errorf("n=%d: got %dx%d cells of %d/%d, want %dx%d of 27/4", c.n, l.cols, l.rows, l.cell, l.gap, c.cols, c.rows)
		}
	}
}

// Mirrors arenaRebuildSelect: own fighters + randoms + imports, grouped into slots when over capacity.
func TestSlotGrouping(t *testing.T) {
	const own, randoms = 11, 1
	for _, w := range []int{320, 427} {
		capacity := arenaGridCapacity(w)
		for imports := 0; imports <= 6000; imports++ {
			free := capacity - own - randoms
			if free < 1 {
				free = 1
			}
			cells := own + randoms
			if imports <= free {
				cells += imports
			} else {
				per := (imports + free - 1) / free
				cells += (imports + per - 1) / per
			}
			if cells > capacity {
				t.Fatalf("w=%d imports=%d: %d cells exceed capacity %d", w, imports, cells, capacity)
			}
			l := arenaGridFor(cells, w)
			if l.cols*l.rows < cells {
				t.Fatalf("w=%d imports=%d: grid %dx%d holds fewer than %d cells", w, imports, l.cols, l.rows, cells)
			}
		}
	}
}

func readDef(t *testing.T) []string {
	b, err := os.ReadFile("system.def")
	if err != nil {
		t.Fatal(err)
	}
	return strings.Split(strings.ReplaceAll(string(b), "\r\n", "\n"), "\n")
}

func get(lines []string, sec, key string) (string, int) {
	cur, n, val := "", 0, ""
	for _, l := range lines {
		if s := arenaSection(l); s != "" {
			cur = s
			continue
		}
		if k, v, ok := arenaKeyVal(l); ok && cur == sec && k == key {
			n++
			val = v
		}
	}
	return val, n
}

// The real shipped system.def, after a 1500-character import.
func TestRealMotif1500(t *testing.T) {
	lines := readDef(t)
	w := arenaMotifWidth(lines)
	if w != 427 {
		t.Fatalf("shipped motif width = %d, want 427", w)
	}
	const own, randoms, imports = 11, 1, 1500
	free := arenaGridCapacity(w) - own - randoms
	per := (imports + free - 1) / free
	cells := own + randoms + (imports+per-1)/per
	l := arenaGridFor(cells, w)
	t.Logf("1500 imports -> %d cells (%d fighters per shared cell), grid %dx%d of %d-unit cells", cells, per, l.cols, l.rows, l.cell)

	out, changed := arenaApplyMotif(lines, arenaGridSettings(l, w))
	if !changed {
		t.Fatal("system.def was not changed")
	}
	for k, want := range arenaGridSettings(l, w)["select info"] {
		got, n := get(out, "select info", k)
		if n != 1 || got != want {
			t.Errorf("[Select Info] %s = %q (x%d), want %q once", k, got, n, want)
		}
	}
	if rows, _ := get(out, "select info", "rows"); rows != strconv.Itoa(l.rows) {
		t.Errorf("rows = %s", rows)
	}
	// nothing outside the managed keys may change
	if len(out) < len(lines) {
		t.Errorf("lines were lost: %d -> %d", len(lines), len(out))
	}
	// second run changes nothing
	again, changed2 := arenaApplyMotif(out, arenaGridSettings(l, w))
	if changed2 || strings.Join(again, "\n") != strings.Join(out, "\n") {
		t.Error("applying the same layout twice is not stable")
	}
	// going back to a small roster restores full-size cells and art
	small, _ := arenaApplyMotif(out, arenaGridSettings(arenaGridFor(14, w), w))
	if v, _ := get(small, "select info", "cell.size"); v != "27, 27" {
		t.Errorf("small roster cell.size = %q", v)
	}
	if v, _ := get(small, "select info", "portrait.scale"); v != "1, 1" {
		t.Errorf("small roster portrait.scale = %q", v)
	}
}

// An older system.def without the new keys gets them added inside [Select Info].
func TestOlderMotifGetsKeys(t *testing.T) {
	lines := readDef(t)
	drop := map[string]bool{"portrait.scale": true, "cell.slot.offset": true, "p1.cursor.done.scale": true}
	var old []string
	sec := ""
	for _, l := range lines {
		if s := arenaSection(l); s != "" {
			sec = s
		}
		if k, _, ok := arenaKeyVal(l); ok && sec == "select info" && drop[k] {
			continue
		}
		old = append(old, l)
	}
	l := arenaGridFor(500, 427)
	out, changed := arenaApplyMotif(old, arenaGridSettings(l, 427))
	if !changed {
		t.Fatal("not changed")
	}
	for k := range drop {
		if _, n := get(out, "select info", k); n != 1 {
			t.Errorf("%s present %d times after apply, want 1", k, n)
		}
	}
	// still one [Select Info] section, and the next section header is intact
	count := 0
	for _, x := range out {
		if arenaSection(x) == "select info" {
			count++
		}
	}
	if count != 1 {
		t.Errorf("%d [Select Info] sections", count)
	}
}

func TestPrintTable(t *testing.T) {
	for _, n := range []int{12, 36, 60, 100, 160, 231} {
		l := arenaGridFor(n, 427)
		t.Logf("%4d cells: %2dx%d, cell %2d (art x%.2f), strip top y=%d", n, l.cols, l.rows, l.cell, l.scale, arenaGridBottom-l.rows*pitchOf(l))
	}
}

// The big grid starts above 68 fighters on 16:9 only, and holds 400+ without slot sharing.
func TestMegaGrid(t *testing.T) {
	if l := arenaGridFor(arenaMegaFrom, 427); l.mega {
		t.Errorf("n=%d should still use the strip", arenaMegaFrom)
	}
	if l := arenaGridFor(arenaMegaFrom+1, 427); !l.mega {
		t.Errorf("n=%d should use the big grid", arenaMegaFrom+1)
	}
	for _, n := range []int{69, 130, 400, 450} {
		l := arenaGridFor(n, 427)
		if !l.mega || l.cols*l.rows < n {
			t.Errorf("n=%d: mega=%v %dx%d cells of %d", n, l.mega, l.cols, l.rows, l.cell)
		}
	}
	if l := arenaGridFor(400, 427); l.cell < 9 {
		t.Errorf("400 fighters should get cells of at least 9 units, got %d", l.cell)
	}
	if c := arenaGridCapacity(427); c < 600 {
		t.Errorf("big grid capacity %d, want at least 600", c)
	}
	for n := 1; n <= 3000; n += 7 {
		if arenaGridFor(n, 320).mega {
			t.Fatalf("4:3 must keep the strip (n=%d)", n)
		}
	}
	t.Logf("400 fighters: %+v", arenaGridFor(400, 427))
}
