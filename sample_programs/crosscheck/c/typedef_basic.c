/* Self-checking C test: typedef names used as types in decls and params. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

typedef int myint;
typedef unsigned int u32;
typedef myint alias;   /* typedef of a typedef */

myint add(myint a, alias b) { return a + b; }

int main() {
    myint x = 40;
    u32 y = 2;
    alias z = add(x, y);   /* 42 */
    pr(z == 42 && x == 40 && y == 2);
    return 0;
}
