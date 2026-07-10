/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

int main() {
    int a[5]; int i;
    for (i = 0; i < 5; i++) a[i] = i * i;   /* 0,1,4,9,16 */
    int *p = a;          /* array decays to pointer */
    p = p + 2;           /* -> &a[2] */
    int viaptr = *p + *(p + 1);             /* 4 + 9 = 13 */
    int idx = p[1] - p[-1];                 /* 9 - 1 = 8 */
    pr(viaptr == 13 && idx == 8 && *(a + 4) == 16);
    return 0;
}
