---
name: mysql-connector-cpp-m
description: Talk to a MySQL server from C++ modules (X DevAPI, its C API, or JDBC) with mcpp, without installing a client library.
---

# MySQL Connector/C++ as modules

```toml
[dependencies]
mcpplibs.mwrap.mysql-connector-cpp = "26.7.0.1"
```

```cpp
#include <cstdio>
import mcpplibs.mwrap.mysql_connector_cpp;

int main() {
    try {
        mysqlx::Session session("mysqlx://user:password@127.0.0.1:33060");
        mysqlx::Row row = session.sql("SELECT ?").bind(42).execute().fetchOne();
        std::printf("%d\n", row[0].get<int>());
    } catch (const mysqlx::Error& error) {
        std::printf("%s\n", error.what());
        return 1;
    }
}
```

- The X DevAPI uses the X Protocol port (33060), not 3306.
- Names are upstream's: `mysqlx::`, `mysqlx_*`, `sql::`.
- Depend on the wrapper only: naming `compat.mysql-connector-cpp` as well is refused
  ("two variants"), since the wrapper patches one of its headers.
- Every `#include` goes before the first `import`.
- Macros: constants are `mcpplibs::mwrap::mysql_connector_cpp::macros::<NAME>`; for `OPT_*(...)`
  and `PARAM_*(...)` include `<mwrap/mysql-connector-cpp/macros.hpp>` first.

| Feature | Adds |
|---|---|
| `jdbc` | `sql::`; get the driver with `mcpplibs::mwrap::mysql_connector_cpp::get_mysql_driver_instance()`. Linux needs glibc (aarch64: build with LLVM). |

More: [usage.md](usage.md).
