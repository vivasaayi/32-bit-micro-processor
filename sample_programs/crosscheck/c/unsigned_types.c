/* Self-checking C test: unsigned/signed specifiers (mapped to 32-bit int). */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

unsigned int sum(unsigned int a, unsigned int b) { return a + b; }

int main() {
    unsigned int a = 100;
    signed int b = 23;
    unsigned c = 5;             /* bare 'unsigned' == unsigned int */
    signed char ch = 65;        /* 'A' */
    pr(sum(a, b) == 123 && c == 5 && ch == 65 && (a + c) == 105);
    return 0;
}
