/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

/* Globals: scalar (init + zero-init), array with initializer, a struct, and
   state mutated across function calls. All live in .data. */
int total = 100;
int histogram[5] = {0, 0, 0, 0, 0};
int calls;                      /* zero-initialized */

struct Config { int width; int height; int flags; };
struct Config cfg;              /* zero-initialized struct in .data */

void record(int bucket) { histogram[bucket] = histogram[bucket] + 1; calls = calls + 1; }

int area() { return cfg.width * cfg.height; }

int main() {
    record(0); record(2); record(2); record(4);   /* calls=4 */
    total = total + histogram[2];                  /* 100 + 2 = 102 */
    cfg.width = 6; cfg.height = 7; cfg.flags = 1;

    pr(total == 102 && calls == 4 &&
       histogram[2] == 2 && histogram[1] == 0 &&
       area() == 42 && cfg.flags == 1);
    return 0;
}
