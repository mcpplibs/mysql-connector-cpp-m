// The X DevAPI, the C API and the constants through the modules alone; nothing
// here needs a server.
#include <cstdio>
#include <cstring>
#include <sstream>
#include <string>

import mcpplibs.mwrap.mysql_connector_cpp;

namespace m = mcpplibs::mwrap::mysql_connector_cpp;

namespace {
int failures = 0;
void check(bool ok, const char* what) {
    if (!ok) {
        std::printf("FAIL: %s\n", what);
        ++failures;
    }
}
}  // namespace

int main() {
    mysqlx::Value text(std::string("mcpp"));
    check(text.get<std::string>() == "mcpp", "a string value");
    check(mysqlx::Value(42).get<int>() == 42, "an int value");
    check(m::nullvalue.isNull(), "the null value");

    mysqlx::DbDoc document(R"({"name":"mcpp","n":1})");
    check(document["n"].get<int>() == 1, "a document field");
    std::ostringstream printed;
    printed << text;  // operator<< found by argument-dependent lookup
    check(printed.str() == "mcpp", "printing a value");

    mysqlx::SessionSettings settings(mysqlx::SessionOption::HOST, "127.0.0.1",
                                     mysqlx::SessionOption::PORT, 1);
    check(settings.has_option(mysqlx::SessionOption::HOST), "session settings");

    // Port 1 has no server: both APIs report it.
    bool thrown = false;
    try {
        mysqlx::Session session("mysqlx://root@127.0.0.1:1");
    } catch (const mysqlx::Error&) {
        thrown = true;
    }
    check(thrown, "mysqlx::Error from a closed port");

    mysqlx_error_t* error = nullptr;
    mysqlx_session_t* session = mysqlx_get_session_from_url("mysqlx://root@127.0.0.1:1", &error);
    check(session == nullptr && error != nullptr, "a C API error from a closed port");
    if (error) {
        check(mysqlx_error_message(error) != nullptr, "the C API error message");
        mysqlx_free(error);
    }

    check(m::macros::DEFAULT_MYSQLX_PORT == 33060, "DEFAULT_MYSQLX_PORT");
    check(m::macros::RESULT_OK == 0, "RESULT_OK");
    check(std::strlen(m::macros::MYSQL_CONCPP_VERSION) > 0, "MYSQL_CONCPP_VERSION");

    if (!failures) std::printf("ok\n");
    return failures ? 1 : 0;
}
