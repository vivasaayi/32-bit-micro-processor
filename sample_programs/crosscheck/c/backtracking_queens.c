/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

/* N-Queens solution counter: recursion + backtracking over an array passed by
   pointer (array decays to int*). Known counts: N=4 -> 2, N=5 -> 10, N=6 -> 4. */
int safe(int *cols, int row, int col) {
    int i;
    for (i = 0; i < row; i++) {
        int c = cols[i];
        int d = row - i;
        if (c == col || c == col - d || c == col + d) return 0;
    }
    return 1;
}

int solve(int *cols, int row, int n) {
    if (row == n) return 1;
    int count = 0;
    int col;
    for (col = 0; col < n; col++) {
        if (safe(cols, row, col)) {
            cols[row] = col;
            count += solve(cols, row + 1, n);
        }
    }
    return count;
}

int main() {
    int cols[8];
    int q4 = solve(cols, 0, 4);
    int q5 = solve(cols, 0, 5);
    int q6 = solve(cols, 0, 6);
    pr(q4 == 2 && q5 == 10 && q6 == 4);
    return 0;
}
