/* Self-checking C test: string literals + char* indexing (both toolchains). */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

int slen(char *s) { int n = 0; while (s[n]) n++; return n; }
int seq(char *a, char *b) { int i = 0; while (a[i] && a[i] == b[i]) i++; return a[i] == b[i]; }

int main() {
    char *s = "Hello";
    char *t = "Hello";
    char *u = "World";
    pr(slen(s) == 5 && s[0] == 'H' && s[4] == 'o' &&
       seq(s, t) && !seq(s, u) && "abc"[1] == 'b' && slen("") == 0);
    return 0;
}
