package main

// Copies of the two motif-parsing helpers from patch 0003 (src/arena_import.go),
// so arena_grid.go (patch 0008) can be tested without building the whole engine.

import "strings"

func arenaSection(line string) string {
	t := strings.TrimSpace(line)
	if i := strings.Index(t, ";"); i >= 0 {
		t = strings.TrimSpace(t[:i])
	}
	if strings.HasPrefix(t, "[") && strings.HasSuffix(t, "]") {
		return strings.ToLower(strings.TrimSpace(t[1 : len(t)-1]))
	}
	return ""
}

func arenaKeyVal(line string) (string, string, bool) {
	t := line
	if i := strings.Index(t, ";"); i >= 0 {
		t = t[:i]
	}
	k, v, ok := strings.Cut(t, "=")
	if !ok {
		return "", "", false
	}
	return strings.ToLower(strings.TrimSpace(k)), strings.Trim(strings.TrimSpace(v), `"`), true
}
