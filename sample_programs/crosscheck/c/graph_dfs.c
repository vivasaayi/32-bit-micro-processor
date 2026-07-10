/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}

/* Depth-first search over a graph as an adjacency matrix (row-major, n x n).
   Recursion + a visited[] array; counts nodes reachable from node 0. */
int dfs(int *adj, int *visited, int u, int n) {
    visited[u] = 1;
    int count = 1, v;
    for (v = 0; v < n; v++) {
        if (adj[u * n + v] && !visited[v]) count += dfs(adj, visited, v, n);
    }
    return count;
}

int main() {
    int n = 6;
    int adj[36], visited[6], i;
    for (i = 0; i < 36; i++) adj[i] = 0;
    /* edges: 0-1, 1-2, 0-3, 4-5 (4,5 unreachable from 0) */
    adj[0*6+1]=1; adj[1*6+0]=1;
    adj[1*6+2]=1; adj[2*6+1]=1;
    adj[0*6+3]=1; adj[3*6+0]=1;
    adj[4*6+5]=1; adj[5*6+4]=1;
    for (i = 0; i < 6; i++) visited[i] = 0;
    int reach = dfs(adj, visited, 0, n);   /* {0,1,2,3} = 4 */
    pr(reach == 4 && visited[2] == 1 && visited[4] == 0);
    return 0;
}
