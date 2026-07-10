/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

/* In-place insertion sort over an int array; nested loops + element shifting. */
void sort(int *a, int n) {
    int i, j, key;
    for (i = 1; i < n; i++) {
        key = a[i];
        j = i - 1;
        while (j >= 0 && a[j] > key) { a[j + 1] = a[j]; j = j - 1; }
        a[j + 1] = key;
    }
}

int main() {
    int a[8]; a[0]=5;a[1]=2;a[2]=9;a[3]=1;a[4]=5;a[5]=6;a[6]=3;a[7]=8;
    sort(a, 8);
    int ok = 1, i;
    for (i = 1; i < 8; i++) if (a[i - 1] > a[i]) ok = 0;   /* sorted ascending */
    pr(ok && a[0] == 1 && a[7] == 9 && a[3] == 5);
    return 0;
}
