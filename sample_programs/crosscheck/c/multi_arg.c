/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

int combine(int a, int b, int c) { return a*100 + b*10 + c; }   /* nested exprs */
int main() { pr(combine(1,2,3) == 123); return 0; }
