/*
 * Parser Implementation
 * Recursive descent parser for C language subset
 */

#include "parser.h"
#include "ast.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/*
 * Front-end symbol tables kept during a single parse.
 *
 * These let the recursive-descent parser recognise typedef names as types and
 * fold enum constants into integer literals, so the type checker and code
 * generator never need to know about typedef/enum at all. A translation unit is
 * compiled per process invocation, so file-static storage (reset in parse()) is
 * sufficient and avoids threading extra state through every grammar rule.
 */
#define MAX_TYPEDEFS 256
static char *g_typedef_names[MAX_TYPEDEFS];
static Type *g_typedef_types[MAX_TYPEDEFS];
static int g_typedef_count;

#define MAX_ENUM_CONSTS 512
static char *g_enum_names[MAX_ENUM_CONSTS];
static int g_enum_values[MAX_ENUM_CONSTS];
static int g_enum_count;

// Deep-copy a Type so each declaration owns its own tree (free_ast frees types).
static Type *clone_type(Type *t) {
  if (!t)
    return NULL;
  if (t->base_type == TYPE_POINTER)
    return create_pointer_type(clone_type(t->element_type));
  if (t->base_type == TYPE_ARRAY)
    return create_array_type(clone_type(t->element_type), t->array_size);
  if (t->base_type == TYPE_STRUCT) // preserve the tag so the layout is findable
    return create_struct_type(t->name ? t->name : "");
  if (t->base_type == TYPE_ENUM)
    return create_enum_type(t->name ? t->name : "");
  return create_type(t->base_type);
}

static Type *lookup_typedef(const char *name) {
  for (int i = 0; i < g_typedef_count; i++) {
    if (strcmp(g_typedef_names[i], name) == 0)
      return g_typedef_types[i];
  }
  return NULL;
}

static void register_typedef(const char *name, Type *type) {
  if (g_typedef_count >= MAX_TYPEDEFS)
    return;
  g_typedef_names[g_typedef_count] = strdup(name);
  g_typedef_types[g_typedef_count] = type; // owned by the table
  g_typedef_count++;
}

static int lookup_enum_const(const char *name, int *out_value) {
  for (int i = 0; i < g_enum_count; i++) {
    if (strcmp(g_enum_names[i], name) == 0) {
      *out_value = g_enum_values[i];
      return 1;
    }
  }
  return 0;
}

static void register_enum_const(const char *name, int value) {
  if (g_enum_count >= MAX_ENUM_CONSTS)
    return;
  g_enum_names[g_enum_count] = strdup(name);
  g_enum_values[g_enum_count] = value;
  g_enum_count++;
}

static void reset_frontend_tables(void) {
  for (int i = 0; i < g_typedef_count; i++) {
    free(g_typedef_names[i]);
    free_type(g_typedef_types[i]);
  }
  for (int i = 0; i < g_enum_count; i++)
    free(g_enum_names[i]);
  g_typedef_count = 0;
  g_enum_count = 0;
  struct_table_reset();
}

// Error reporting
void parser_error(Parser *parser, const char *message) {
  Token *token = peek(parser);
  printf("Parse error at line %d, column %d: %s\n", token->line, token->column,
         message);
  printf("Near token: %s\n",
         token->value ? token->value : token_type_name(token->type));
  parser->had_error = 1;
}

// Token manipulation helpers
int match(Parser *parser, TokenType type) {
  if (check(parser, type)) {
    advance(parser);
    return 1;
  }
  return 0;
}

int check(Parser *parser, TokenType type) {
  if (is_at_end(parser))
    return 0;
  return peek(parser)->type == type;
}

Token *advance(Parser *parser) {
  if (!is_at_end(parser))
    parser->current++;
  return previous(parser);
}

Token *peek(Parser *parser) { return &parser->tokens->tokens[parser->current]; }

Token *previous(Parser *parser) {
  return &parser->tokens->tokens[parser->current - 1];
}

int is_at_end(Parser *parser) { return peek(parser)->type == TOK_EOF; }

// Forward declarations for recursive functions
AstNode *parse_ternary(Parser *parser);
AstNode *parse_logical_or(Parser *parser);
static Type *parse_struct_type(Parser *parser);

// Main parse function
AstNode *parse(TokenList *tokens) {
  Parser parser = {.tokens = tokens, .current = 0, .had_error = 0};

  reset_frontend_tables();
  AstNode *program = parse_program(&parser);

  if (parser.had_error) {
    if (program)
      free_ast(program);
    return NULL;
  }

  return program;
}

// Parse program (list of declarations)
AstNode *parse_program(Parser *parser) {
  AstNode *program = create_compound_stmt();

  while (!is_at_end(parser)) {
    AstNode *decl = parse_declaration(parser);
    if (decl) {
      add_child(program, decl);
    } else if (parser->had_error) {
      // Synchronize after error - ensure we make progress
      int old_current = parser->current;
      while (!is_at_end(parser) && !check(parser, TOK_SEMICOLON) &&
             !check(parser, TOK_LBRACE) && !check(parser, TOK_RBRACE)) {
        advance(parser);
      }
      if (check(parser, TOK_SEMICOLON))
        advance(parser);
      // If we didn't make any progress, force advance to prevent infinite loop
      if (parser->current == old_current && !is_at_end(parser)) {
        advance(parser);
      }
      parser->had_error = 0; // Reset error state
    } else {
      // If no declaration was parsed and no error was set, break to avoid
      // infinite loop
      break;
    }
  }

  return program;
}

// True if the current token begins a (non-struct/enum) type: a primitive
// keyword, an unsigned/signed specifier, or a registered typedef name. Used to
// tell a variable/function declaration apart from an expression statement.
static int is_type_start(Parser *parser) {
  switch (peek(parser)->type) {
  case TOK_INT:
  case TOK_CHAR:
  case TOK_FLOAT:
  case TOK_DOUBLE:
  case TOK_VOID:
  case TOK_BOOL:
  case TOK_UNSIGNED:
  case TOK_SIGNED:
  case TOK_STRUCT:
    return 1;
  case TOK_IDENTIFIER:
    return lookup_typedef(peek(parser)->value) != NULL;
  default:
    return 0;
  }
}

static AstNode *finish_function_declaration(Parser *parser, Type *return_type,
                                            const char *name);
static AstNode *finish_variable_declaration(Parser *parser, Type *type,
                                            const char *name);

// Parse declaration
AstNode *parse_declaration(Parser *parser) {
  if (check(parser, TOK_ENUM)) {
    return parse_enum_declaration(parser);
  }
  if (check(parser, TOK_TYPEDEF)) {
    return parse_typedef_declaration(parser);
  }

  // Type-introduced declarations (primitives, unsigned/signed, typedef names,
  // and struct types/definitions). The type is parsed EXACTLY ONCE — a struct
  // body would otherwise be registered twice and its fields doubled.
  if (is_type_start(parser)) {
    Type *type = parse_type(parser);
    if (!type) {
      parser_error(parser, "Expected type specifier");
      return NULL;
    }

    // `struct Tag { ... };` — a pure definition with no declarator.
    if (check(parser, TOK_SEMICOLON)) {
      advance(parser);
      const char *tag =
          (type->base_type == TYPE_STRUCT && type->name) ? type->name : "";
      AstNode *d = create_struct_decl(tag, NULL);
      free_type(type);
      return d;
    }

    if (!check(parser, TOK_IDENTIFIER)) {
      parser_error(parser, "Expected identifier");
      free_type(type);
      return NULL;
    }
    char *name = strdup(peek(parser)->value);
    advance(parser);

    AstNode *decl;
    if (check(parser, TOK_LPAREN)) {
      decl = finish_function_declaration(parser, type, name); // owns type
    } else {
      decl = finish_variable_declaration(parser, type, name); // owns type
    }
    free(name);
    return decl;
  }

  // If not a declaration, try to parse as statement (for top-level expressions)
  return parse_statement(parser);
}

// Finish a function declaration: the return type and name are already parsed
// and the current token is '('. Consumes `return_type`; `name` is borrowed.
static AstNode *finish_function_declaration(Parser *parser, Type *return_type,
                                            const char *name) {
  if (!match(parser, TOK_LPAREN)) {
    parser_error(parser, "Expected '(' after function name");
    free_type(return_type);
    return NULL;
  }

  AstNode *params = parse_parameter_list(parser);

  if (!match(parser, TOK_RPAREN)) {
    parser_error(parser, "Expected ')' after parameters");
    free_type(return_type);
    if (params)
      free_ast(params);
    return NULL;
  }

  AstNode *body = NULL;
  if (check(parser, TOK_LBRACE)) {
    body = parse_compound_statement(parser);
    if (!body) {
      free_type(return_type);
      if (params)
        free_ast(params);
      return NULL;
    }
  } else if (!match(parser, TOK_SEMICOLON)) {
    parser_error(parser, "Expected '{' or ';' after function declaration");
    free_type(return_type);
    if (params)
      free_ast(params);
    return NULL;
  }

  AstNode *func = create_function_decl(name, return_type, params, body);
  return func;
}

// Parse a complete function declaration starting at the return type.
AstNode *parse_function_declaration(Parser *parser) {
  Type *return_type = parse_type(parser);
  if (!return_type) {
    parser_error(parser, "Expected return type");
    return NULL;
  }
  if (!check(parser, TOK_IDENTIFIER)) {
    parser_error(parser, "Expected function name");
    free_type(return_type);
    return NULL;
  }
  char *name = strdup(peek(parser)->value);
  advance(parser);
  AstNode *func = finish_function_declaration(parser, return_type, name);
  free(name);
  return func;
}

// Parse a single declarator body: optional `[size]` then optional `= init`.
// Consumes `type` (folds an array type into it) but NOT the trailing ','/';'.
static AstNode *parse_one_declarator(Parser *parser, Type *type,
                                     const char *name) {
  if (match(parser, TOK_LBRACKET)) {
    int array_size = 0;
    if (check(parser, TOK_INT_LITERAL)) {
      array_size = atoi(peek(parser)->value);
      advance(parser);
    } else if (!check(parser, TOK_RBRACKET)) {
      parser_error(parser, "Expected array size or ']'");
      free_type(type);
      return NULL;
    }
    if (!match(parser, TOK_RBRACKET)) {
      parser_error(parser, "Expected ']' after array size");
      free_type(type);
      return NULL;
    }
    type = create_array_type(type, array_size);
  }

  AstNode *initializer = NULL;
  if (match(parser, TOK_ASSIGN)) {
    if (check(parser, TOK_LBRACE) && type->base_type == TYPE_ARRAY)
      initializer = parse_array_initializer(parser);
    else
      initializer = parse_expression(parser);
    if (!initializer) {
      free_type(type);
      return NULL;
    }
  }
  return create_variable_decl(name, type, initializer);
}

// Finish a variable declaration once the base type and first name are known.
// Supports several comma-separated declarators sharing the base type
// (int a, b, *p, c[4];) by returning an AST_DECL_GROUP; a lone declarator is
// returned directly. `type` is the shared base template (consumed here);
// `name` is borrowed.
static AstNode *finish_variable_declaration(Parser *parser, Type *type,
                                            const char *name) {
  AstNode *first = parse_one_declarator(parser, clone_type(type), name);
  if (!first) {
    free_type(type);
    return NULL;
  }

  if (!check(parser, TOK_COMMA)) {
    free_type(type); // template no longer needed
    if (!match(parser, TOK_SEMICOLON)) {
      parser_error(parser, "Expected ';' after variable declaration");
      free_ast(first);
      return NULL;
    }
    return first;
  }

  // Multiple declarators: wrap them in a declaration group.
  AstNode *group = create_ast_node(AST_DECL_GROUP);
  add_child(group, first);
  while (match(parser, TOK_COMMA)) {
    Type *t = clone_type(type);
    while (match(parser, TOK_MULTIPLY))
      t = create_pointer_type(t);
    if (!check(parser, TOK_IDENTIFIER)) {
      parser_error(parser, "Expected declarator name");
      free_type(t);
      free_type(type);
      free_ast(group);
      return NULL;
    }
    char *nm = strdup(peek(parser)->value);
    advance(parser);
    AstNode *d = parse_one_declarator(parser, t, nm);
    free(nm);
    if (!d) {
      free_type(type);
      free_ast(group);
      return NULL;
    }
    add_child(group, d);
  }
  free_type(type);

  if (!match(parser, TOK_SEMICOLON)) {
    parser_error(parser, "Expected ';' after variable declaration");
    free_ast(group);
    return NULL;
  }
  return group;
}

// Parse variable declaration
AstNode *parse_variable_declaration(Parser *parser) {
  Type *type = parse_type(parser);
  if (!type) {
    parser_error(parser, "Expected type specifier");
    return NULL;
  }

  if (!check(parser, TOK_IDENTIFIER)) {
    parser_error(parser, "Expected variable name");
    free_type(type);
    return NULL;
  }

  char *name = strdup(peek(parser)->value);
  advance(parser);

  AstNode *decl = finish_variable_declaration(parser, type, name);
  free(name);
  return decl;
}

// Parse a struct type reference or definition and return its Type:
//   struct Tag              -> reference to a (possibly forward) struct
//   struct Tag { fields }   -> definition; registers the field layout
//   struct { fields }       -> anonymous definition (given a synthetic tag)
// Only the type is produced here; any declarator (name, '*', ';') is handled by
// the caller, so this works uniformly for globals, locals, params, and typedefs.
static int g_anon_struct_seq = 0;
static Type *parse_struct_type(Parser *parser) {
  advance(parser); // consume 'struct'

  char tag[64];
  if (check(parser, TOK_IDENTIFIER)) {
    snprintf(tag, sizeof(tag), "%s", peek(parser)->value);
    advance(parser);
  } else {
    snprintf(tag, sizeof(tag), "__anon_struct_%d", g_anon_struct_seq++);
  }

  if (check(parser, TOK_LBRACE)) {
    advance(parser); // consume '{'
    StructLayout *layout = struct_register(tag);
    while (!check(parser, TOK_RBRACE) && !is_at_end(parser)) {
      Type *ftype = parse_type(parser); // handles primitives, ptr, struct, typedef
      if (!ftype) {
        parser_error(parser, "Expected field type in struct");
        return NULL;
      }
      // One or more comma-separated declarators: int a, b, *p;
      do {
        Type *this_type = ftype;
        while (match(parser, TOK_MULTIPLY))
          this_type = create_pointer_type(this_type);
        if (!check(parser, TOK_IDENTIFIER)) {
          parser_error(parser, "Expected field name in struct");
          return NULL;
        }
        char *fname = strdup(peek(parser)->value);
        advance(parser);
        // Optional fixed-size array field: int buf[8];
        if (match(parser, TOK_LBRACKET)) {
          int n = 0;
          if (check(parser, TOK_INT_LITERAL)) {
            n = (int)strtol(peek(parser)->value, NULL, 0);
            advance(parser);
          }
          if (!match(parser, TOK_RBRACKET)) {
            parser_error(parser, "Expected ']' in struct array field");
            free(fname);
            return NULL;
          }
          this_type = create_array_type(this_type, n);
        }
        struct_add_field(layout, fname, this_type);
        free(fname);
      } while (match(parser, TOK_COMMA));

      if (!match(parser, TOK_SEMICOLON)) {
        parser_error(parser, "Expected ';' after struct field");
        return NULL;
      }
    }
    if (!match(parser, TOK_RBRACE)) {
      parser_error(parser, "Expected '}' after struct body");
      return NULL;
    }
  }

  return create_struct_type(tag);
}

// Top-level `struct Tag { ... };` definition (no declarator). Declarators that
// happen to use a struct type are routed through parse_declaration instead.
AstNode *parse_struct_declaration(Parser *parser) {
  Type *st = parse_struct_type(parser);
  if (!st)
    return NULL;
  char *tag = st->name ? strdup(st->name) : strdup("");
  free_type(st);
  if (!match(parser, TOK_SEMICOLON)) {
    parser_error(parser, "Expected ';' after struct declaration");
    free(tag);
    return NULL;
  }
  AstNode *struct_decl = create_struct_decl(tag, NULL);
  free(tag);
  return struct_decl;
}

// Parse enum declaration: enum [Name] { A, B = 5, C, ... };
// Each enumerator is registered as a compile-time integer constant; parse_primary
// then folds uses of the name into an int literal, so no other pass sees enums.
AstNode *parse_enum_declaration(Parser *parser) {
  advance(parser); // consume 'enum'

  char *name = NULL;
  if (check(parser, TOK_IDENTIFIER)) {
    name = strdup(peek(parser)->value);
    advance(parser);
  }

  if (!match(parser, TOK_LBRACE)) {
    parser_error(parser, "Expected '{' after enum");
    free(name);
    return NULL;
  }

  int next_value = 0;
  while (!check(parser, TOK_RBRACE) && !is_at_end(parser)) {
    if (!check(parser, TOK_IDENTIFIER)) {
      parser_error(parser, "Expected enumerator name");
      free(name);
      return NULL;
    }
    char *enumerator = strdup(peek(parser)->value);
    advance(parser);

    // Optional explicit value: = <[-]int-literal | enum-constant>
    if (match(parser, TOK_ASSIGN)) {
      int sign = 1;
      if (match(parser, TOK_MINUS))
        sign = -1;
      if (match(parser, TOK_INT_LITERAL)) {
        next_value = sign * (int)strtol(previous(parser)->value, NULL, 0);
      } else if (check(parser, TOK_IDENTIFIER) &&
                 lookup_enum_const(peek(parser)->value, &next_value)) {
        next_value *= sign;
        advance(parser);
      } else {
        parser_error(parser,
                     "Enum value must be an integer or a prior enumerator");
        free(enumerator);
        free(name);
        return NULL;
      }
    }

    register_enum_const(enumerator, next_value);
    free(enumerator);
    next_value++;

    if (!match(parser, TOK_COMMA))
      break; // last enumerator (trailing comma already consumed if present)
  }

  if (!match(parser, TOK_RBRACE)) {
    parser_error(parser, "Expected '}' after enumerators");
    free(name);
    return NULL;
  }
  if (!match(parser, TOK_SEMICOLON)) {
    parser_error(parser, "Expected ';' after enum declaration");
    free(name);
    return NULL;
  }

  AstNode *enum_decl = create_enum_decl(name ? name : "", NULL);
  free(name);
  return enum_decl;
}

// Parse typedef declaration (placeholder)
AstNode *parse_typedef_declaration(Parser *parser) {
  advance(parser); // consume 'typedef'

  Type *type = parse_type(parser);
  if (!type) {
    parser_error(parser, "Expected type in typedef");
    return NULL;
  }

  if (!check(parser, TOK_IDENTIFIER)) {
    parser_error(parser, "Expected identifier in typedef");
    free_type(type);
    return NULL;
  }

  char *name = strdup(peek(parser)->value);
  advance(parser);

  if (!match(parser, TOK_SEMICOLON)) {
    parser_error(parser, "Expected ';' after typedef");
    free(name);
    free_type(type);
    return NULL;
  }

  // Remember the name so later declarations recognise it as a type. The table
  // owns a private copy; the AST node keeps its own via create_typedef_decl.
  register_typedef(name, clone_type(type));

  AstNode *typedef_decl = create_typedef_decl(name, type);
  free(name);
  return typedef_decl;
}

// Parse statement
AstNode *parse_statement(Parser *parser) {
  // Check for declarations first (for local variables)
  if (is_type_start(parser)) {
    return parse_variable_declaration(parser);
  }

  if (check(parser, TOK_LBRACE)) {
    return parse_compound_statement(parser);
  }
  if (check(parser, TOK_IF)) {
    return parse_if_statement(parser);
  }
  if (check(parser, TOK_WHILE)) {
    return parse_while_statement(parser);
  }
  if (check(parser, TOK_FOR)) {
    return parse_for_statement(parser);
  }
  if (check(parser, TOK_SWITCH)) {
    return parse_switch_statement(parser);
  }
  if (check(parser, TOK_CASE)) {
    return parse_case_statement(parser);
  }
  if (check(parser, TOK_DEFAULT)) {
    return parse_default_statement(parser);
  }
  if (check(parser, TOK_RETURN)) {
    return parse_return_statement(parser);
  }
  if (check(parser, TOK_BREAK)) {
    return parse_break_statement(parser);
  }
  if (check(parser, TOK_CONTINUE)) {
    return parse_continue_statement(parser);
  }

  return parse_expression_statement(parser);
}

// Parse compound statement
AstNode *parse_compound_statement(Parser *parser) {
  if (!match(parser, TOK_LBRACE)) {
    parser_error(parser, "Expected '{'");
    return NULL;
  }

  AstNode *compound = create_compound_stmt();

  while (!check(parser, TOK_RBRACE) && !is_at_end(parser)) {
    AstNode *stmt = parse_statement(parser);
    if (stmt) {
      add_child(compound, stmt);
    } else if (parser->had_error) {
      // Error recovery - ensure we make progress to avoid infinite loops
      int old_current = parser->current;
      while (!is_at_end(parser) && !check(parser, TOK_SEMICOLON) &&
             !check(parser, TOK_RBRACE)) {
        advance(parser);
      }
      if (check(parser, TOK_SEMICOLON))
        advance(parser);
      // If we didn't make any progress, force advance to prevent infinite loop
      if (parser->current == old_current && !is_at_end(parser)) {
        advance(parser);
      }
      parser->had_error = 0;
    } else {
      // If no statement was parsed and no error was set, we need to break
      // to avoid infinite loop
      break;
    }
  }

  if (!match(parser, TOK_RBRACE)) {
    parser_error(parser, "Expected '}'");
    free_ast(compound);
    return NULL;
  }

  return compound;
}

// Parse if statement
AstNode *parse_if_statement(Parser *parser) {
  advance(parser); // consume 'if'

  if (!match(parser, TOK_LPAREN)) {
    parser_error(parser, "Expected '(' after 'if'");
    return NULL;
  }

  AstNode *condition = parse_expression(parser);
  if (!condition)
    return NULL;

  if (!match(parser, TOK_RPAREN)) {
    parser_error(parser, "Expected ')' after if condition");
    free_ast(condition);
    return NULL;
  }

  AstNode *then_stmt = parse_statement(parser);
  if (!then_stmt) {
    free_ast(condition);
    return NULL;
  }

  AstNode *else_stmt = NULL;
  if (match(parser, TOK_ELSE)) {
    else_stmt = parse_statement(parser);
    if (!else_stmt) {
      free_ast(condition);
      free_ast(then_stmt);
      return NULL;
    }
  }

  return create_if_stmt(condition, then_stmt, else_stmt);
}

// Parse while statement
AstNode *parse_while_statement(Parser *parser) {
  advance(parser); // consume 'while'

  if (!match(parser, TOK_LPAREN)) {
    parser_error(parser, "Expected '(' after 'while'");
    return NULL;
  }

  AstNode *condition = parse_expression(parser);
  if (!condition)
    return NULL;

  if (!match(parser, TOK_RPAREN)) {
    parser_error(parser, "Expected ')' after while condition");
    free_ast(condition);
    return NULL;
  }

  AstNode *body = parse_statement(parser);
  if (!body) {
    free_ast(condition);
    return NULL;
  }

  return create_while_stmt(condition, body);
}

// Parse for statement (simplified)
AstNode *parse_for_statement(Parser *parser) {
  advance(parser); // consume 'for'

  if (!match(parser, TOK_LPAREN)) {
    parser_error(parser, "Expected '(' after 'for'");
    return NULL;
  }

  // init clause: a declaration or an expression statement (both consume ';'),
  // or empty. Always produce a non-NULL node so the children layout is a fixed
  // [init, cond, incr, body] that codegen can index unambiguously.
  AstNode *init;
  if (check(parser, TOK_SEMICOLON)) {
    advance(parser); // consume ';'
    init = create_expression_stmt(create_int_literal(0)); // no-op
  } else if (check(parser, TOK_INT) || check(parser, TOK_CHAR) ||
             check(parser, TOK_FLOAT) || check(parser, TOK_DOUBLE) ||
             check(parser, TOK_VOID) || check(parser, TOK_BOOL)) {
    init = parse_variable_declaration(parser); // consumes ';'
  } else {
    init = parse_expression_statement(parser); // consumes ';'
  }
  if (!init) return NULL;

  // condition clause: an expression (empty -> always true), terminated by ';'.
  AstNode *cond;
  if (check(parser, TOK_SEMICOLON)) {
    cond = create_int_literal(1);
  } else {
    cond = parse_expression(parser);
  }
  if (!match(parser, TOK_SEMICOLON)) {
    parser_error(parser, "Expected ';' after for condition");
    return NULL;
  }

  // increment clause: an expression (empty -> no-op), terminated by ')'.
  AstNode *incr;
  if (check(parser, TOK_RPAREN)) {
    incr = create_int_literal(0);
  } else {
    incr = parse_expression(parser);
  }
  if (!match(parser, TOK_RPAREN)) {
    parser_error(parser, "Expected ')' after for clauses");
    return NULL;
  }

  AstNode *body = parse_statement(parser);
  if (!body)
    return NULL;

  return create_for_stmt(init, cond, incr, body);
}

// Parse switch statement
AstNode *parse_switch_statement(Parser *parser) {
  advance(parser); // consume 'switch'

  if (!match(parser, TOK_LPAREN)) {
    parser_error(parser, "Expected '(' after 'switch'");
    return NULL;
  }

  AstNode *condition = parse_expression(parser);
  if (!condition)
    return NULL;

  if (!match(parser, TOK_RPAREN)) {
    parser_error(parser, "Expected ')' after switch condition");
    free_ast(condition);
    return NULL;
  }

  if (!match(parser, TOK_LBRACE)) {
    parser_error(parser, "Expected '{' after switch statement");
    free_ast(condition);
    return NULL;
  }

  AstNode *body = create_compound_stmt();
  AstNode *switch_stmt = create_switch_stmt(condition, body);

  while (!is_at_end(parser) && !check(parser, TOK_RBRACE)) {
    AstNode *case_stmt = parse_case_statement(parser);
    if (case_stmt) {
      add_child(body, case_stmt);
    } else if (parser->had_error) {
      // Error recovery - ensure we make progress
      int old_current = parser->current;
      while (!is_at_end(parser) && !check(parser, TOK_RBRACE) &&
             !check(parser, TOK_CASE) && !check(parser, TOK_DEFAULT)) {
        advance(parser);
      }
      // If we didn't make any progress, force advance to prevent infinite loop
      if (parser->current == old_current && !is_at_end(parser)) {
        advance(parser);
      }
      parser->had_error = 0;
    } else {
      // If no case statement was parsed and no error was set, break to avoid
      // infinite loop
      break;
    }
  }

  if (!match(parser, TOK_RBRACE)) {
    parser_error(parser, "Expected '}' after switch statement");
    free_ast(switch_stmt);
    return NULL;
  }

  return switch_stmt;
}

// Parse case statement
AstNode *parse_case_statement(Parser *parser) {
  advance(parser); // consume 'case'

  AstNode *value = parse_expression(parser);
  if (!value)
    return NULL;

  if (!match(parser, TOK_COLON)) {
    parser_error(parser, "Expected ':' after case value");
    free_ast(value);
    return NULL;
  }

  AstNode *stmt = parse_statement(parser);
  if (!stmt) {
    free_ast(value);
    return NULL;
  }

  return create_case_stmt(value, stmt);
}

// Parse default statement
AstNode *parse_default_statement(Parser *parser) {
  advance(parser); // consume 'default'

  if (!match(parser, TOK_COLON)) {
    parser_error(parser, "Expected ':' after default");
    return NULL;
  }

  AstNode *stmt = parse_statement(parser);
  if (!stmt) {
    return NULL;
  }

  return create_default_stmt(stmt);
}

// Parse return statement
AstNode *parse_return_statement(Parser *parser) {
  advance(parser); // consume 'return'

  AstNode *value = NULL;
  if (!check(parser, TOK_SEMICOLON)) {
    value = parse_expression(parser);
    if (!value)
      return NULL;
  }

  if (!match(parser, TOK_SEMICOLON)) {
    parser_error(parser, "Expected ';' after return statement");
    if (value)
      free_ast(value);
    return NULL;
  }

  return create_return_stmt(value);
}

// Parse break statement
AstNode *parse_break_statement(Parser *parser) {
  advance(parser); // consume 'break'

  if (!match(parser, TOK_SEMICOLON)) {
    parser_error(parser, "Expected ';' after 'break'");
    return NULL;
  }

  return create_break_stmt();
}

// Parse continue statement
AstNode *parse_continue_statement(Parser *parser) {
  advance(parser); // consume 'continue'

  if (!match(parser, TOK_SEMICOLON)) {
    parser_error(parser, "Expected ';' after 'continue'");
    return NULL;
  }

  return create_continue_stmt();
}

// Parse expression statement
AstNode *parse_expression_statement(Parser *parser) {
  AstNode *expr = parse_expression(parser);
  if (!expr)
    return NULL;

  if (!match(parser, TOK_SEMICOLON)) {
    parser_error(parser, "Expected ';' after expression");
    free_ast(expr);
    return NULL;
  }

  return create_expression_stmt(expr);
}

// Parse expression (assignment level)
AstNode *parse_expression(Parser *parser) { return parse_assignment(parser); }

// Parse assignment
AstNode *parse_assignment(Parser *parser) {
  AstNode *expr = parse_ternary(parser);
  if (!expr)
    return NULL;

  if (match(parser, TOK_ASSIGN) || match(parser, TOK_PLUS_ASSIGN) ||
      match(parser, TOK_MINUS_ASSIGN) || match(parser, TOK_MUL_ASSIGN) ||
      match(parser, TOK_DIV_ASSIGN) || match(parser, TOK_MOD_ASSIGN) ||
      match(parser, TOK_AND_ASSIGN) || match(parser, TOK_OR_ASSIGN) ||
      match(parser, TOK_XOR_ASSIGN) || match(parser, TOK_SHL_ASSIGN) ||
      match(parser, TOK_SHR_ASSIGN)) {

    TokenType op = previous(parser)->type;
    AstNode *right = parse_assignment(parser);
    if (!right) {
      free_ast(expr);
      return NULL;
    }

    return create_assignment(expr, right, op);
  }

  return expr;
}

// Parse ternary operator (condition ? true_expr : false_expr)
AstNode *parse_ternary(Parser *parser) {
  AstNode *expr = parse_logical_or(parser);
  if (!expr)
    return NULL;

  if (match(parser, TOK_QUESTION)) {
    AstNode *true_expr = parse_expression(parser);
    if (!true_expr) {
      free_ast(expr);
      return NULL;
    }

    if (!match(parser, TOK_COLON)) {
      parser_error(parser, "Expected ':' in ternary operator");
      free_ast(expr);
      free_ast(true_expr);
      return NULL;
    }

    AstNode *false_expr = parse_ternary(parser); // Right associative
    if (!false_expr) {
      free_ast(expr);
      free_ast(true_expr);
      return NULL;
    }

    return create_ternary_op(expr, true_expr, false_expr);
  }

  return expr;
}

// Parse logical OR
AstNode *parse_logical_or(Parser *parser) {
  AstNode *expr = parse_logical_and(parser);
  if (!expr)
    return NULL;

  while (match(parser, TOK_OR)) {
    TokenType op = previous(parser)->type;
    AstNode *right = parse_logical_and(parser);
    if (!right) {
      free_ast(expr);
      return NULL;
    }
    expr = create_binary_op(expr, right, op);
  }

  return expr;
}

// Parse logical AND
AstNode *parse_logical_and(Parser *parser) {
  AstNode *expr = parse_bitwise_or(parser);
  if (!expr)
    return NULL;

  while (match(parser, TOK_AND)) {
    TokenType op = previous(parser)->type;
    AstNode *right = parse_bitwise_or(parser);
    if (!right) {
      free_ast(expr);
      return NULL;
    }
    expr = create_binary_op(expr, right, op);
  }

  return expr;
}

// Parse bitwise OR
AstNode *parse_bitwise_or(Parser *parser) {
  AstNode *expr = parse_bitwise_xor(parser);
  if (!expr)
    return NULL;

  while (match(parser, TOK_BITOR)) {
    TokenType op = previous(parser)->type;
    AstNode *right = parse_bitwise_xor(parser);
    if (!right) {
      free_ast(expr);
      return NULL;
    }
    expr = create_binary_op(expr, right, op);
  }

  return expr;
}

// Parse bitwise XOR
AstNode *parse_bitwise_xor(Parser *parser) {
  AstNode *expr = parse_bitwise_and(parser);
  if (!expr)
    return NULL;

  while (match(parser, TOK_BITXOR)) {
    TokenType op = previous(parser)->type;
    AstNode *right = parse_bitwise_and(parser);
    if (!right) {
      free_ast(expr);
      return NULL;
    }
    expr = create_binary_op(expr, right, op);
  }

  return expr;
}

// Parse bitwise AND
AstNode *parse_bitwise_and(Parser *parser) {
  AstNode *expr = parse_equality(parser);
  if (!expr)
    return NULL;

  while (match(parser, TOK_BITAND)) {
    TokenType op = previous(parser)->type;
    AstNode *right = parse_equality(parser);
    if (!right) {
      free_ast(expr);
      return NULL;
    }
    expr = create_binary_op(expr, right, op);
  }

  return expr;
}

// Parse equality
AstNode *parse_equality(Parser *parser) {
  AstNode *expr = parse_comparison(parser);
  if (!expr)
    return NULL;

  while (match(parser, TOK_EQ) || match(parser, TOK_NE)) {
    TokenType op = previous(parser)->type;
    AstNode *right = parse_comparison(parser);
    if (!right) {
      free_ast(expr);
      return NULL;
    }
    expr = create_binary_op(expr, right, op);
  }

  return expr;
}

// Parse comparison
AstNode *parse_comparison(Parser *parser) {
  AstNode *expr = parse_shift(parser);
  if (!expr)
    return NULL;

  while (match(parser, TOK_GT) || match(parser, TOK_GE) ||
         match(parser, TOK_LT) || match(parser, TOK_LE)) {
    TokenType op = previous(parser)->type;
    AstNode *right = parse_shift(parser);
    if (!right) {
      free_ast(expr);
      return NULL;
    }
    expr = create_binary_op(expr, right, op);
  }

  return expr;
}

// Parse shift
AstNode *parse_shift(Parser *parser) {
  AstNode *expr = parse_term(parser);
  if (!expr)
    return NULL;

  while (match(parser, TOK_SHL) || match(parser, TOK_SHR)) {
    TokenType op = previous(parser)->type;
    AstNode *right = parse_term(parser);
    if (!right) {
      free_ast(expr);
      return NULL;
    }
    expr = create_binary_op(expr, right, op);
  }

  return expr;
}

// Parse term (+ -)
AstNode *parse_term(Parser *parser) {
  AstNode *expr = parse_factor(parser);
  if (!expr)
    return NULL;

  while (match(parser, TOK_PLUS) || match(parser, TOK_MINUS)) {
    TokenType op = previous(parser)->type;
    AstNode *right = parse_factor(parser);
    if (!right) {
      free_ast(expr);
      return NULL;
    }
    expr = create_binary_op(expr, right, op);
  }

  return expr;
}

// Parse factor (* / %)
AstNode *parse_factor(Parser *parser) {
  AstNode *expr = parse_unary(parser);
  if (!expr)
    return NULL;

  while (match(parser, TOK_MULTIPLY) || match(parser, TOK_DIVIDE) ||
         match(parser, TOK_MODULO)) {
    TokenType op = previous(parser)->type;
    AstNode *right = parse_unary(parser);
    if (!right) {
      free_ast(expr);
      return NULL;
    }
    expr = create_binary_op(expr, right, op);
  }

  return expr;
}

// Parse unary
AstNode *parse_unary(Parser *parser) {
  // sizeof(type) / sizeof(typedef-name) / sizeof(struct Tag) -> constant bytes.
  // Folded to an int literal here so the rest of the pipeline sees a constant.
  if (match(parser, TOK_SIZEOF)) {
    int had_paren = match(parser, TOK_LPAREN);
    if (is_type_start(parser)) {
      Type *t = parse_type(parser);
      int sz = type_size(t);
      free_type(t);
      if (had_paren && !match(parser, TOK_RPAREN)) {
        parser_error(parser, "Expected ')' after sizeof type");
        return NULL;
      }
      return create_int_literal(sz);
    }
    // sizeof <expr>: not statically typed here; assume a machine word.
    AstNode *e = had_paren ? parse_expression(parser) : parse_unary(parser);
    if (e)
      free_ast(e);
    if (had_paren && !match(parser, TOK_RPAREN)) {
      parser_error(parser, "Expected ')' after sizeof expression");
      return NULL;
    }
    return create_int_literal(4);
  }

  if (match(parser, TOK_NOT) || match(parser, TOK_BITNOT) ||
      match(parser, TOK_MINUS) || match(parser, TOK_PLUS) ||
      match(parser, TOK_INCREMENT) || match(parser, TOK_DECREMENT) ||
      match(parser, TOK_MULTIPLY) || match(parser, TOK_BITAND)) {

    TokenType op = previous(parser)->type;
    AstNode *expr = parse_unary(parser);
    if (!expr)
      return NULL;

    return create_unary_op(expr, op);
  }

  return parse_postfix(parser);
}

// Parse postfix
AstNode *parse_postfix(Parser *parser) {
  AstNode *expr = parse_primary(parser);
  if (!expr)
    return NULL;

  while (1) {
    if (match(parser, TOK_LPAREN)) {
      expr = parse_function_call(parser, expr);
      if (!expr)
        return NULL;
    } else if (match(parser, TOK_LBRACKET)) {
      expr = parse_array_access(parser, expr);
      if (!expr)
        return NULL;
    } else if (match(parser, TOK_DOT) || match(parser, TOK_ARROW)) {
      expr = parse_member_access(parser, expr);
      if (!expr)
        return NULL;
    } else if (match(parser, TOK_INCREMENT) || match(parser, TOK_DECREMENT)) {
      TokenType op = previous(parser)->type;
      expr = create_postfix_op(expr, op);
    } else {
      break;
    }
  }

  return expr;
}

// Parse primary
AstNode *parse_primary(Parser *parser) {
  if (match(parser, TOK_INT_LITERAL)) {
    // strtol with base 0 auto-detects decimal (42) and hex (0x2A).
    int value = (int)strtol(previous(parser)->value, NULL, 0);
    return create_int_literal(value);
  }

  if (match(parser, TOK_FLOAT_LITERAL)) {
    float value = atof(previous(parser)->value);
    return create_float_literal(value);
  }

  if (match(parser, TOK_CHAR_LITERAL)) {
    // The lexer already strips the quotes and decodes escapes, storing the
    // decoded character at value[0] (value[1] is the NUL terminator).
    char value = previous(parser)->value[0];
    return create_char_literal(value);
  }

  if (match(parser, TOK_STRING_LITERAL)) {
    char *value = strdup(previous(parser)->value);
    AstNode *node = create_string_literal(value);
    free(value);
    return node;
  }

  if (match(parser, TOK_BOOL_LITERAL)) {
    Token *token = previous(parser);
    int value = (strcmp(token->value, "true") == 0) ? 1 : 0;
    return create_bool_literal(value);
  }

  if (match(parser, TOK_IDENTIFIER)) {
    const char *name = previous(parser)->value;
    // NULL is a null pointer constant == 0.
    if (strcmp(name, "NULL") == 0)
      return create_int_literal(0);
    // Enum constants are compile-time integers: fold them to a literal here so
    // the rest of the pipeline treats them as ordinary ints.
    int enum_value;
    if (lookup_enum_const(name, &enum_value))
      return create_int_literal(enum_value);
    return create_identifier(name);
  }

  if (match(parser, TOK_LPAREN)) {
    AstNode *expr = parse_expression(parser);
    if (!expr)
      return NULL;

    if (!match(parser, TOK_RPAREN)) {
      parser_error(parser, "Expected ')' after expression");
      free_ast(expr);
      return NULL;
    }

    return expr;
  }

  parser_error(parser, "Expected expression");
  return NULL;
}

// Parse function call
AstNode *parse_function_call(Parser *parser, AstNode *callee) {
  AstNode *args = parse_argument_list(parser);

  if (!match(parser, TOK_RPAREN)) {
    parser_error(parser, "Expected ')' after function arguments");
    if (args)
      free_ast(args);
    return NULL;
  }

  return create_function_call(callee, args);
}

// Parse array access
AstNode *parse_array_access(Parser *parser, AstNode *array) {
  AstNode *index = parse_expression(parser);
  if (!index)
    return NULL;

  if (!match(parser, TOK_RBRACKET)) {
    parser_error(parser, "Expected ']' after array index");
    free_ast(index);
    return NULL;
  }

  return create_array_access(array, index);
}

// Parse member access
AstNode *parse_member_access(Parser *parser, AstNode *object) {
  TokenType access_type = previous(parser)->type;

  if (!check(parser, TOK_IDENTIFIER)) {
    parser_error(parser, "Expected member name");
    return NULL;
  }

  char *member = strdup(peek(parser)->value);
  advance(parser);

  AstNode *result;
  if (access_type == TOK_DOT) {
    result = create_member_access(object, member);
  } else {
    result = create_pointer_access(object, member);
  }

  free(member);
  return result;
}

// Parse type
Type *parse_type(Parser *parser) {
  Type *base = NULL;

  // struct types (reference or inline definition)
  if (check(parser, TOK_STRUCT)) {
    base = parse_struct_type(parser);
    if (!base)
      return NULL;
    while (match(parser, TOK_MULTIPLY))
      base = create_pointer_type(base);
    return base;
  }

  // Optional signedness specifier. The core is 32-bit two's-complement; we map
  // unsigned/signed onto the existing int/char kinds (a documented
  // simplification) so the front end accepts `unsigned int`, `signed char`, and
  // bare `unsigned`/`signed`.
  if (match(parser, TOK_UNSIGNED) || match(parser, TOK_SIGNED)) {
    if (match(parser, TOK_CHAR))
      base = create_type(TYPE_CHAR);
    else if (match(parser, TOK_INT))
      base = create_type(TYPE_INT);
    else
      base = create_type(TYPE_INT); // bare `unsigned` / `signed` == int
    // Fall through to pointer handling below.
  } else if (match(parser, TOK_INT)) {
    base = create_type(TYPE_INT);
  } else if (match(parser, TOK_FLOAT)) {
    base = create_type(TYPE_FLOAT);
  } else if (match(parser, TOK_CHAR)) {
    base = create_type(TYPE_CHAR);
  } else if (match(parser, TOK_VOID)) {
    base = create_type(TYPE_VOID);
  } else if (match(parser, TOK_DOUBLE)) {
    base = create_type(TYPE_DOUBLE);
  } else if (match(parser, TOK_BOOL)) {
    base = create_type(TYPE_BOOL);
  } else if (match(parser, TOK_IDENTIFIER)) {
    char *name = strdup(previous(parser)->value);
    // A typedef name resolves to a fresh copy of its underlying type, so the
    // type checker and code generator only ever see primitive/pointer types.
    Type *td = lookup_typedef(name);
    if (td)
      base = clone_type(td);
    else
      base = create_custom_type(name); // unknown custom type (e.g., uint8_t)
    free(name);
  }
  if (!base)
    return NULL;
  // Handle pointer types: int*, uint8_t*, etc.
  while (match(parser, TOK_MULTIPLY)) {
    base = create_pointer_type(base);
  }
  return base;
}

// Parse parameter list
AstNode *parse_parameter_list(Parser *parser) {
  AstNode *params = create_parameter_list();

  if (check(parser, TOK_RPAREN)) {
    return params; // Empty parameter list
  }
  // `f(void)` is an explicitly empty parameter list — consume the lone `void`
  // and stop (a bare `void` parameter has no name, which would otherwise create
  // a nameless parameter that later passes crash on).
  if (check(parser, TOK_VOID) &&
      parser->tokens->tokens[parser->current + 1].type == TOK_RPAREN) {
    advance(parser); // consume 'void'
    return params;
  }
  do {
    Type *type = parse_type(parser);
    if (!type) {
      parser_error(parser, "Expected parameter type");
      // Error recovery: advance to avoid infinite loop
      if (!is_at_end(parser)) {
        advance(parser);
      }
      free_ast(params);
      return NULL;
    }

    char *name = NULL;
    if (check(parser, TOK_IDENTIFIER)) {
      name = strdup(peek(parser)->value);
      advance(parser);
    }

    AstNode *param = create_parameter(name, type);
    add_child(params, param);

    if (!match(parser, TOK_COMMA)) {
      break;
    }

    // Handle trailing comma: if next token is ')', break out of loop
    if (check(parser, TOK_RPAREN)) {
      break;
    }
  } while (!is_at_end(parser));

  return params;
}

// Parse argument list
AstNode *parse_argument_list(Parser *parser) {
  AstNode *args = create_argument_list();

  if (check(parser, TOK_RPAREN)) {
    return args; // Empty argument list
  }
  do {
    AstNode *expr = parse_expression(parser);
    if (!expr) {
      // Error recovery: advance to avoid infinite loop
      if (!is_at_end(parser)) {
        advance(parser);
      }
      free_ast(args);
      return NULL;
    }
    add_child(args, expr);

    if (!match(parser, TOK_COMMA)) {
      break;
    }

    // Handle trailing comma: if next token is ')', break out of loop
    if (check(parser, TOK_RPAREN)) {
      break;
    }
  } while (!is_at_end(parser));

  return args;
}

// Parse array initializer: {expr1, expr2, expr3}
AstNode *parse_array_initializer(Parser *parser) {
  if (!match(parser, TOK_LBRACE)) {
    parser_error(parser, "Expected '{' for array initializer");
    return NULL;
  }

  AstNode *initializer = create_array_initializer();

  if (match(parser, TOK_RBRACE)) {
    return initializer; // Empty initializer
  }
  do {
    AstNode *expr = parse_expression(parser);
    if (!expr) {
      // Error recovery: advance to avoid infinite loop
      if (!is_at_end(parser)) {
        advance(parser);
      }
      free_ast(initializer);
      return NULL;
    }
    add_child(initializer, expr);

    if (!match(parser, TOK_COMMA)) {
      break;
    }

    // Handle trailing comma: if next token is '}', break out of loop
    if (check(parser, TOK_RBRACE)) {
      break;
    }
  } while (!is_at_end(parser));

  if (!match(parser, TOK_RBRACE)) {
    parser_error(parser, "Expected '}' after array initializer");
    free_ast(initializer);
    return NULL;
  }

  return initializer;
}