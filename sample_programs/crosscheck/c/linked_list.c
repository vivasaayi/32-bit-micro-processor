/* Self-checking C test. Prints PASS/FAIL over the UART via putchar. */
void putchar(int c);
void emit(int c) { putchar(c); }
void pr(int ok) {
    if (ok) { emit(80); emit(65); emit(83); emit(83); }   /* PASS */
    else    { emit(70); emit(65); emit(73); emit(76); }   /* FAIL */
    emit(10);
}
void *malloc(int n);

struct Node { int val; struct Node *next; };

int main() {
    struct Node *head = 0;
    int i;
    for (i = 5; i >= 1; i--) {           /* build 1,2,3,4,5 */
        struct Node *n = malloc(sizeof(struct Node));
        n->val = i; n->next = head; head = n;
    }
    int sum = 0; struct Node *p = head;
    while (p != NULL) { sum += p->val; p = p->next; }
    pr(sum == 15 && head->val == 1 && head->next->next->val == 3);
    return 0;
}
