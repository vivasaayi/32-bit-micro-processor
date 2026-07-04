/* Insertion sort for AruviOS. */
void putchar(int c);
void puts2(char *s) { int i = 0; while (s[i]) { putchar(s[i]); i++; } }
void putint(int x) { if (x >= 10) putint(x / 10); putchar(48 + x % 10); }
void show(int *a, int n) { int i; for (i = 0; i < n; i++) { putint(a[i]); putchar(' '); } putchar('\n'); }
void sort(int *a, int n) {
    int i, j, key;
    for (i = 1; i < n; i++) { key = a[i]; j = i - 1; while (j >= 0 && a[j] > key) { a[j+1] = a[j]; j--; } a[j+1] = key; }
}
int main() {
    int a[8]; a[0]=5;a[1]=2;a[2]=9;a[3]=1;a[4]=5;a[5]=6;a[6]=3;a[7]=8;
    puts2("before: "); show(a, 8);
    sort(a, 8);
    puts2("after:  "); show(a, 8);
    return 0;
}
