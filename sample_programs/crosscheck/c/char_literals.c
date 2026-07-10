/* Self-checking C test: character literals and escape sequences. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

int main() {
    char a = 'A', z = 'Z', zero = '0';
    char nl = '\n', tab = '\t', sp = ' ', bs = '\\';
    pr(a == 65 && z == 90 && zero == 48 &&
       nl == 10 && tab == 9 && sp == 32 && bs == 92 &&
       'N' == 78 && ('9' - '0') == 9 && 'a' + 1 == 'b');
    return 0;
}
