/* Self-checking C: arithmetic result checked, prints PASS/FAIL via the
   built-in memory-mapped putchar (UART 0x10000000). Bare-metal on the Aruvi core. */
void putchar(int c);            /* provided by the AruviCompiler runtime */

void emit(int c) { putchar(c); }

void print_result(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

int main() {
    int a = 7 * 6;          /* 42 */
    int b = 100 / 10;       /* 10 */
    int c = 17 % 5;         /* 2  */
    int r = a + b - c;      /* 50 */
    print_result(r == 50);
    return 0;
}
