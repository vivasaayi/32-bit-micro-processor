/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

int main() { int t=0; int i; int j;
  for (i=0;i<3;i=i+1) for (j=0;j<3;j=j+1) t = t + 1;
  pr(t == 9); return 0; }
