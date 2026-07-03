/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}
void *malloc(int n);

/* Binary search tree: recursion + heap allocation + struct pointers. */
struct Node { int val; struct Node *left; struct Node *right; };

struct Node *make(int v) {
    struct Node *n = malloc(sizeof(struct Node));
    n->val = v; n->left = NULL; n->right = NULL;
    return n;
}

struct Node *insert(struct Node *root, int v) {
    if (root == NULL) return make(v);
    if (v < root->val) root->left = insert(root->left, v);
    else               root->right = insert(root->right, v);
    return root;
}

int sum(struct Node *root) {
    if (root == NULL) return 0;
    return root->val + sum(root->left) + sum(root->right);
}

int height(struct Node *root) {
    if (root == NULL) return 0;
    int l = height(root->left);
    int r = height(root->right);
    return (l > r ? l : r) + 1;
}

/* Count nodes whose value lies in [lo, hi]. */
int count_range(struct Node *root, int lo, int hi) {
    if (root == NULL) return 0;
    int here = (root->val >= lo && root->val <= hi) ? 1 : 0;
    return here + count_range(root->left, lo, hi) + count_range(root->right, lo, hi);
}

int main() {
    struct Node *root = NULL;
    int vals[7]; vals[0]=5; vals[1]=3; vals[2]=8; vals[3]=1; vals[4]=4; vals[5]=7; vals[6]=9;
    int i;
    for (i = 0; i < 7; i++) root = insert(root, vals[i]);
    /* sum=37, height=3, values in [3,8] = {3,4,5,7,8} = 5 */
    pr(sum(root) == 37 && height(root) == 3 && count_range(root, 3, 8) == 5);
    return 0;
}
