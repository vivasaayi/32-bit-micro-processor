/* Self-checking C test: enum constants (default, explicit, and continued). */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

enum Color { RED, GREEN, BLUE };            /* 0, 1, 2 */
enum Flags { A = 1, B = 2, C = 4, D };      /* 1, 2, 4, 5 (D continues) */
enum { LO = 10, HI = LO };                  /* anonymous; HI mirrors LO */

int main() {
    pr(RED == 0 && GREEN == 1 && BLUE == 2 &&
       A == 1 && B == 2 && C == 4 && D == 5 &&
       (A | C) == 5 && HI == 10 && (BLUE + D) == 7);
    return 0;
}
