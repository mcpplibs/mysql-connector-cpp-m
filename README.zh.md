# mysql-connector-cpp-m

> 把 MySQL Connector/C++ 做成 mcpp 的 C++ 模块。

[English](README.md) · 简体中文 · [Upstream](https://github.com/mysql/mysql-connector-cpp) · [Releases](https://github.com/mcpplibs/mysql-connector-cpp-m/releases) · [mcpp](https://github.com/mcpp-community/mcpp) · [Index](https://github.com/mcpplibs/mcpp-index)

[![CI](https://github.com/mcpplibs/mysql-connector-cpp-m/actions/workflows/ci.yml/badge.svg)](https://github.com/mcpplibs/mysql-connector-cpp-m/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

X DevAPI（`mysqlx::`）、它的 C 接口（`mysqlx_*`）和 JDBC 接口（`sql::`），保持上游原名。
库本体是 `compat.mysql-connector-cpp` 26.7.0，由你的工具链从源码编译，不需要安装或配置任何东西。

## Modules

- `import mcpplibs.mwrap.mysql_connector_cpp;`：下面除 `jdbc` 外的全部，`jdbc` 由同名 feature 加入
- `import mcpplibs.mwrap.mysql_connector_cpp.devapi;`：X DevAPI
- `import mcpplibs.mwrap.mysql_connector_cpp.xapi;`：C 接口
- `import mcpplibs.mwrap.mysql_connector_cpp.macros;`：头文件里以宏定义的常量
- `import mcpplibs.mwrap.mysql_connector_cpp.jdbc;`：JDBC 接口（feature `jdbc`）

> More Modules API -> [Usage and API](docs/usage.md)

## 快速开始

```sh
mcpp new app --template mcpplibs.mwrap.mysql_connector_cpp@26.7.0
cd app && MYSQLX_URL=mysqlx://user:password@host:33060 mcpp run
```

在已有项目中：

```toml
[dependencies]
mcpplibs.mwrap.mysql_connector_cpp = "26.7.0"
```

```cpp
import mcpplibs.mwrap.mysql_connector_cpp;

int main() {
    mysqlx::Session session("mysqlx://user:password@127.0.0.1:33060");
    mysqlx::Row row = session.sql("SELECT 6 * 7").execute().fetchOne();
    return row[0].get<int>() == 42 ? 0 : 1;
}
```

| Feature | 用途 |
|---|---|
| `jdbc` | JDBC 接口（`sql::`）；会引入 `wellwei.libmysqlclient` |

<details open>
<summary>Learn or use with an Agent</summary>

```text
Run `mcpp info mcpplibs.mwrap.mysql_connector_cpp --agent-skill-doc`, look at the project in the current directory, tell me what this library can do for it and ask what I want to know or do before changing anything.
```

</details>

## 平台

- Linux（x86_64 的 GCC 或 LLVM；aarch64 的 LLVM）和 Windows（LLVM）经过测试。macOS arm64 有单独的 workflow。
- 启用 `jdbc` 时 Linux 需要 glibc：aarch64 上 mcpp 默认的 GCC 目标是 musl，请用 LLVM 构建。
- 只依赖本包即可。本包给 `compat.mysql-connector-cpp` 的一个头文件打了补丁
  （[patches/](patches/)），程序若再直接依赖未打补丁的该包，mcpp 会拒绝构建。
- 同一文件里既包含头文件又导入模块时，所有 `#include` 要放在第一个 `import` 之前。

## 许可证

封装部分是 [Apache-2.0](LICENSE)，© mcpp-community contributors（[NOTICE](NOTICE)）。
MySQL Connector/C++ 保留自己的许可证：GPL-2.0 附 Universal FOSS Exception，见
[上游许可证](upstream/mysql-connector-cpp/LICENSE.txt)和[上游 README](upstream/mysql-connector-cpp/README.txt)。
