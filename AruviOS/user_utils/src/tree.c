/* Binary search tree for AruviOS — exercises malloc via the OS heap. */
void putchar(int c);
void *malloc(int n);
struct Node { int val; struct Node *left; struct Node *right; };

void puts2(char *s) { int i = 0; while (s[i]) { putchar(s[i]); i++; } }
void putint(int x) { if (x < 0) { putchar('-'); x = -x; } if (x >= 10) putint(x / 10); putchar(48 + x % 10); }

struct Node *make(int v) {
    struct Node *n = malloc(sizeof(struct Node));
    n->val = v; n->left = 0; n->right = 0; return n;
}
struct Node *insert(struct Node *r, int v) {
    if (r == 0) return make(v);
    if (v < r->val) r->left = insert(r->left, v);
    else            r->right = insert(r->right, v);
    return r;
}
void inorder(struct Node *r) {
    if (r == 0) return;
    inorder(r->left); putint(r->val); putchar(' '); inorder(r->right);
}

int main() {
    int a[9]; a[0]=5;a[1]=3;a[2]=8;a[3]=1;a[4]=4;a[5]=7;a[6]=9;a[7]=2;a[8]=6;
    struct Node *root = 0; int i;
    for (i = 0; i < 9; i++) root = insert(root, a[i]);
    puts2("BST in-order (heap/malloc): ");
    inorder(root);
    putchar('\n');
    return 0;
}
