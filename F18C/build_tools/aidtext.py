# Aid-screen text for both GeoClock versions.  Sections: (title, [<=5 lines of <=32 chars])
def sections(f18):
    S = []
    S.append(("MOVING THE HOME CURSOR", [
        "FCTN+E UP     FCTN+S LEFT",
        "FCTN+X DOWN   FCTN+D RIGHT",
        "HOLD A KEY TO KEEP MOVING.",
        "THE + MARKER IS YOUR HOME SPOT.",
        "ITS LAT/LON IS ON THE HOME LINE."]))
    if f18:
        S.append(("CITY INFORMATION", [
            "PUT THE CURSOR ON A CITY DOT TO",
            "SEE ITS NAME, COUNTRY, LOCAL",
            "TIME AND UTC OFFSET (WITH DST),",
            "LAT/LON, AND AREA IN SQ MI",
            "(AN ESTIMATE)."]))
    S.append(("SETTING THE CLOCK (T)", [
        "T  START TIME ENTRY. TYPE THE",
        "   LOCAL TIME AS YYMMDDHHMM",
        "   (24-HOUR CLOCK). ENTER=SET,",
        "   FCTN+S=DELETE, FCTN+9=CANCEL.",
        "   A BAD DATE OR TIME CANCELS."]))
    S.append(("PICOPEB SYNC (S AND U)", [
        "S  ASK THE PICOPEB FOR THE TIME.",
        "U  FLIP HOW ITS TIME IS READ:",
        "   LOCAL OR UTC, THEN RESYNC.",
        "A SYNCED CLOCK IS RE-CHECKED AT",
        "THE TOP OF EVERY HOUR."]))
    S.append(("ZONE, TRIM, HZ, 12/24H", [
        "Z / X  ZONE  -1 / +1 HOUR",
        "N / M  ZONE  -30 / +30 MIN",
        ", / .  TRIM  -1 / +1 FRAME/MIN",
        "5 / 6  50 OR 60 HZ FRAME RATE",
        "H      12/24 HOUR CLOCK (AM/PM)"]))
    S.append(("THE CLOCK LINES", [
        "UTC    DATE AND TIME AT 0 DEG",
        "LOCAL  UTC PLUS THE ZONE OFFSET",
        "SUN    LAT/LON UNDER THE SUN",
        "HOME   LAT/LON OF THE + MARKER",
        "ZONE   OFFSET, TRIM, HZ AND TAG"]))
    S.append(("STATUS TAGS (ZONE LINE)", [
        "MAN  CLOCK SET BY HAND",
        "---  WAITING FOR THE PICOPEB",
        "NTP  SYNCED; PICOPEB SENDS LOCAL",
        "NTU  SYNCED; PICOPEB SENDS UTC",
        "NOD  NO PICOPEB DSR FOUND"]))
    S.append(("STATUS TAGS, CONTINUED", [
        "BAD  UNREADABLE PICOPEB REPLY",
        "REJ  PICOPEB TIME OFF BY OVER 2",
        "     MIN: OLD CLOCK KEPT",
        "E#   DSR ERROR CODE #",
        "BAD/REJ SHOW THE RAW REPLY."]))
    S.append(("THE MAP", [
        "BRIGHT AREA IS DAYLIGHT, DARK",
        "AREA IS NIGHT. THE ROUND MARKER",
        "IS THE POINT UNDER THE SUN.",
        "THE DAY/NIGHT EDGE IS REDRAWN",
        "EVERY %s." % ("2 MINUTES" if f18 else "MINUTE")]))
    S.append(("QUITTING AND THIS AID", [
        "Q, FCTN+= OR FCTN+9  QUIT",
        "FCTN+7  OPEN OR CLOSE THIS AID",
        "THE CLOCK AND MAP KEEP RUNNING",
        "WHILE THE AID SCREEN IS OPEN,",
        "BUT KEYS ONLY PAGE OR EXIT."]))
    S.append(("ABOUT", [
        "GEOCLOCK 99/4A WORLD CLOCK",
        "CREATED BY: THE CLASSIC GEEK",
        "USING CLAUDE",
        "F18A / PICO9918 EDITION" if f18 else "GRAPHICS II EDITION",
        "NEEDS G FILE FOR AID/LOWERCASE"]))
    for t, ls in S:
        assert len(ls) <= 5 and all(len(l) <= 32 for l in ls) and len(t) <= 22 + 2, (t, ls)
    return S

FOOT = "FCTN+D=NEXT S=BACK  ENTER=EXIT"
def line(s):
    assert len(s) <= 32, s
    return s.ljust(32)

def orig_pages():
    S = sections(False); n = len(S); out = bytearray()
    for i, (t, ls) in enumerate(S):
        rows = [("AID %d/%d %s" % (i + 1, n, t)), *ls, ""]
        rows += [""] * (7 - len(rows)) + [FOOT]
        assert len(rows) == 8
        out += b''.join(line(r).encode() for r in rows)
    return bytes(out), n

def yel(s):
    assert len(s) <= 32, s
    return bytes((ord(c) + 96) for c in s.ljust(32))
def f18_pages():
    S = sections(True); n = (len(S) + 1) // 2; out = bytearray()
    for p in range(n):
        a = S[2 * p]; b = S[2 * p + 1] if 2 * p + 1 < len(S) else None
        out += yel("AID %d/%d  %s" % (p + 1, n, a[0]))
        for l in a[1] + [""] * (5 - len(a[1])): out += line(l).encode()
        if b:
            out += yel(b[0])
            for l in b[1] + [""] * (5 - len(b[1])): out += line(l).encode()
        else: out += line("").encode() * 6
        out += line("").encode() + yel(FOOT)
        assert len(out) == 448 * (p + 1), len(out)
    return bytes(out), n
if __name__ == '__main__':
    o, n = orig_pages(); f, m = f18_pages(); print(len(o), n, len(f), m)
    for i in range(0, 448, 32): print(''.join(chr(c - 96 if c >= 128 else c) for c in f[i:i+32]))
