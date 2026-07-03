/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

struct Point { int x; int y; };

int main() {
    struct Point p;
    p.x = 3; p.y = 4;
    struct Point q;
    q.x = p.x + 10; q.y = p.y + 20;   /* 13, 24 */
    pr(p.x + p.y == 7 && q.x == 13 && q.y == 24 && &p != &q);
    return 0;
}
