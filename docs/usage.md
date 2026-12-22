# Usage and API

## What is exported

| Module | Contents |
|---|---|
| `...devapi` | what `<mysqlx/xdevapi.h>` declares directly in `mysqlx` |
| `...xapi` | every `mysqlx_*` function, type, enumeration and enumerator of `<mysqlx/xapi.h>` |
| `...jdbc` | what `<mysql/jdbc.h>` declares in `sql` and `sql::mysql` (feature `jdbc`) |
| `...macros` | the object-like macros of the X DevAPI headers that are constants |

`...` is `mcpplibs.mwrap.mysql_connector_cpp`. Not exported: the implementation namespaces
`mysqlx::internal`, `mysqlx::common` (their public names appear in `mysqlx`) and
`sql::mysql::NativeAPI`.

## Declared again

The headers give these internal linkage, which a module cannot export. They are declared in
`mcpplibs::mwrap::mysql_connector_cpp` and forward to the originals:

| Name | Original |
|---|---|
| `nullvalue` | `mysqlx::nullvalue` |
| `get_driver_instance` | `sql::mysql::get_driver_instance` |
| `get_driver_instance_by_name` | `sql::mysql::get_driver_instance_by_name` |
| `get_mysql_driver_instance` | `sql::mysql::get_mysql_driver_instance` |

## Macros

Constants are `mcpplibs::mwrap::mysql_connector_cpp::macros::<NAME>`, for example
`macros::DEFAULT_MYSQLX_PORT` or `macros::RESULT_OK`.

The C API's argument-list helpers (`OPT_HOST(...)`, `PARAM_STRING(...)` and the rest) expand to
several arguments, so they stay macros:

```cpp
#include <mwrap/mysql-connector-cpp/macros.hpp>
import mcpplibs.mwrap.mysql_connector_cpp;
```

While a macro of the same name is defined it expands inside a qualified name too.

## JDBC

```toml
[dependencies]
mcpplibs.mwrap.mysql-connector-cpp = { version = "26.7.0.1", features = ["jdbc"] }
```

```cpp
import mcpplibs.mwrap.mysql_connector_cpp;

namespace m = mcpplibs::mwrap::mysql_connector_cpp;

auto* driver = m::get_mysql_driver_instance();
std::unique_ptr<sql::Connection> connection(driver->connect("tcp://127.0.0.1:3306", "user", "password"));
```

## Maintaining the surface

`python3 tools/surface.py` reads the headers of the installed compat package with clang and
writes `src/{devapi,xapi,jdbc,macros}.cppm`; `--check` fails if they are stale.
