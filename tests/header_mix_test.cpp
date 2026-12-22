// The headers and the import in one translation unit (every include first: GCC
// rejects a header after an import): the module's names are the headers' own
// entities. A macro expands even inside a qualified name, so a constant is read
// from the header first and the macro set aside.
#include <mwrap/mysql-connector-cpp/macros.hpp>
#include <mysqlx/xdevapi.h>

#include <cstdio>
#include <string>
#include <type_traits>

import mcpplibs.mwrap.mysql_connector_cpp;

namespace header {
constexpr auto port = DEFAULT_MYSQLX_PORT;
constexpr auto result_error = RESULT_ERROR;
}  // namespace header
#undef DEFAULT_MYSQLX_PORT
#undef RESULT_ERROR

namespace m = mcpplibs::mwrap::mysql_connector_cpp;

int main() {
    static_assert(m::macros::DEFAULT_MYSQLX_PORT == header::port);
    static_assert(m::macros::RESULT_ERROR == header::result_error);
    static_assert(std::is_same_v<decltype(&::mysqlx_session_close), void (*)(mysqlx_session_t*)>);
    ::mysqlx::Value value(std::string("mcpp"));
    if (value.get<std::string>() != "mcpp") return 1;
    std::printf("ok\n");
    return 0;
}
