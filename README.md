# mysql-connector-cpp-m

> MySQL Connector/C++ as C++ modules for mcpp.

English · [简体中文](README.zh.md) · [Upstream](https://github.com/mysql/mysql-connector-cpp) · [Releases](https://github.com/mcpplibs/mysql-connector-cpp-m/releases) · [mcpp](https://github.com/mcpp-community/mcpp) · [Index](https://github.com/mcpplibs/mcpp-index)

[![CI](https://github.com/mcpplibs/mysql-connector-cpp-m/actions/workflows/ci.yml/badge.svg)](https://github.com/mcpplibs/mysql-connector-cpp-m/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

The X DevAPI (`mysqlx::`), its C API (`mysqlx_*`) and the JDBC API (`sql::`) under their upstream names.
The library is `compat.mysql-connector-cpp` 26.7.0, built from source by your toolchain; nothing is installed or configured.

## Modules

- `import mcpplibs.mwrap.mysql_connector_cpp;`: everything below except `jdbc`, which the `jdbc` feature adds
- `import mcpplibs.mwrap.mysql_connector_cpp.devapi;`: the X DevAPI
- `import mcpplibs.mwrap.mysql_connector_cpp.xapi;`: the C API
- `import mcpplibs.mwrap.mysql_connector_cpp.macros;`: the constants the headers define as macros
- `import mcpplibs.mwrap.mysql_connector_cpp.jdbc;`: the JDBC API (feature `jdbc`)

> More Modules API -> [Usage and API](docs/usage.md)

## Getting started

```sh
mcpp new app --template mcpplibs.mwrap.mysql-connector-cpp@26.7.0.1
cd app && MYSQLX_URL=mysqlx://user:password@host:33060 mcpp run
```

In an existing project:

```toml
[dependencies]
mcpplibs.mwrap.mysql-connector-cpp = "26.7.0.1"
```

```cpp
import mcpplibs.mwrap.mysql_connector_cpp;

int main() {
    mysqlx::Session session("mysqlx://user:password@127.0.0.1:33060");
    mysqlx::Row row = session.sql("SELECT 6 * 7").execute().fetchOne();
    return row[0].get<int>() == 42 ? 0 : 1;
}
```

| Feature | Purpose |
|---|---|
| `jdbc` | the JDBC API (`sql::`); adds `wellwei.libmysqlclient` |

<details open>
<summary>Learn or use with an Agent</summary>

```text
Run `mcpp info mcpplibs.mwrap.mysql-connector-cpp --agent-skill-doc`, look at the project in the current directory, tell me what this library can do for it and ask what I want to know or do before changing anything.
```

</details>

## Platforms

- Linux (x86_64 with GCC or LLVM; aarch64 with LLVM) and Windows (LLVM) are tested. macOS arm64 is not verified yet.
- With `jdbc`, Linux needs glibc: on aarch64, where mcpp's default GCC targets musl, build with LLVM.
- Depend on this package alone. It patches one header of `compat.mysql-connector-cpp`
  ([patches/](patches/)), and mcpp refuses a program that also names that package unpatched.
- A file that both includes headers and imports the module puts every `#include` before the first `import`.

## License

The wrapper is [Apache-2.0](LICENSE), © mcpp-community contributors ([NOTICE](NOTICE)).
MySQL Connector/C++ keeps its own license, GPL-2.0 with the Universal FOSS Exception:
[upstream license](upstream/mysql-connector-cpp/LICENSE.txt), [upstream README](upstream/mysql-connector-cpp/README.txt).
