/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

int classify(int x) { if (x<0) return -1; if (x==0) return 0; return 1; }
int main() { int ok=1;
  if (classify(-5)!=-1) ok=0; if (classify(0)!=0) ok=0; if (classify(9)!=1) ok=0;
  pr(ok); return 0; }
