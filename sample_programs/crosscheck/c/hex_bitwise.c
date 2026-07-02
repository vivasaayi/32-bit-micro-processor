/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

int main() { int a=0xF0; int b=0x0F;
  pr((a|b)==0xFF && (0xFF&0x3C)==0x3C && (1<<4)==16); return 0; }
