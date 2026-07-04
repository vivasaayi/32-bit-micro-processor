/* N-Queens solution counter — a DSA program for AruviOS.
 * Uses only stack arrays (no malloc) and putchar (an ecall syscall in -os mode). */
void putchar(int c);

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
    int count = 0, col;
    for (col = 0; col < n; col++) {
        if (safe(cols, row, col)) { cols[row] = col; count += solve(cols, row + 1, n); }
    }
    return count;
}

void putint(int x) { if (x >= 10) putint(x / 10); putchar(48 + x % 10); }

int main() {
    int cols[8], n;
    for (n = 4; n <= 8; n++) {
        putchar('N'); putchar('='); putint(n); putchar(':'); putchar(' ');
        putint(solve(cols, 0, n));
        putchar('\n');
    }
    return 0;
}
