/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

/* Dynamic programming: minimum number of coins to make 'amount'.
   dp[x] = 1 + min over coins of dp[x-coin]. Classic bottom-up DP over an array. */
int main() {
    int coins[3]; coins[0]=1; coins[1]=3; coins[2]=4;
    int dp[13];
    int BIG = 1000;
    dp[0] = 0;
    int x, c;
    for (x = 1; x <= 12; x++) {
        dp[x] = BIG;
        for (c = 0; c < 3; c++) {
            if (coins[c] <= x) {
                int cand = dp[x - coins[c]] + 1;
                if (cand < dp[x]) dp[x] = cand;
            }
        }
    }
    /* 6 = 3+3 -> 2 ; 12 = 4+4+4 -> 3 ; 11 = 3+4+4 -> 3 ; 8 = 4+4 -> 2 */
    pr(dp[6] == 2 && dp[12] == 3 && dp[11] == 3 && dp[8] == 2);
    return 0;
}
