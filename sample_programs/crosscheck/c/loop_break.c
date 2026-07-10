/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

int main() { int s=0; int i;
  for (i=1;i<=100;i=i+1) { if (i==5) break; s=s+i; }
  pr(s == 10); return 0; }
