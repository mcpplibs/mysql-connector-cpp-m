// The connector's macros as macros, for what a module cannot carry (modules
// export no preprocessor macros): the argument-list helpers of the C API such as
// OPT_HOST(...) and PARAM_STRING(...). Include it before the first import.
#ifndef STATIC_CONCPP
#define STATIC_CONCPP
#endif
#include <mysqlx/xapi.h>
