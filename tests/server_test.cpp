// What a program does with a server, through the modules. Runs when
// MYSQL_TEST_HOST is set (tests/server.sh sets it up on a CI runner); the JDBC
// part with `--features jdbc`.
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>

import mcpplibs.mwrap.mysql_connector_cpp;

namespace m = mcpplibs::mwrap::mysql_connector_cpp;

namespace {

const char* env(const char* name, const char* fallback = "") {
    const char* v = std::getenv(name);
    return v ? v : fallback;
}

int fail(const char* what) {
    std::printf("FAIL: %s\n", what);
    return 1;
}

int xdevapi(const char* ssl_mode) {
    const std::string uri = std::string("mysqlx://") + env("MYSQL_TEST_USER", "root") + ":"
        + env("MYSQL_TEST_PASSWORD") + "@" + env("MYSQL_TEST_HOST") + ":"
        + env("MYSQL_TEST_X_PORT", "33060") + "/?ssl-mode=" + ssl_mode;
    mysqlx::Session session(uri);
    mysqlx::Row row = session.sql("SELECT 'mcpp', 6 * 7").execute().fetchOne();
    if (row[0].get<std::string>() != "mcpp" || row[1].get<int>() != 42) return fail("x sql");

    session.sql("CREATE DATABASE IF NOT EXISTS mcpp_ci").execute();
    mysqlx::Schema schema = session.getSchema("mcpp_ci");
    mysqlx::Collection docs = schema.createCollection("docs", true);
    docs.remove("true").execute();
    docs.add(mysqlx::DbDoc(R"({"name":"mcpp","n":1})")).execute();
    mysqlx::DbDoc found = docs.find("name = :name").bind("name", "mcpp").execute().fetchOne();
    if (found["n"].get<int>() != 1) return fail("x document");
    schema.dropCollection("docs");
    std::printf("x devapi ok (ssl-mode=%s)\n", ssl_mode);
    return 0;
}

#ifdef MCPP_FEATURE_JDBC
int jdbc() {
    sql::mysql::MySQL_Driver* driver = m::get_mysql_driver_instance();
    const std::string url = std::string("tcp://") + env("MYSQL_TEST_HOST") + ":"
        + env("MYSQL_TEST_PORT", "3306");
    std::unique_ptr<sql::Connection> connection(
        driver->connect(url.c_str(), env("MYSQL_TEST_USER", "root"), env("MYSQL_TEST_PASSWORD")));
    std::unique_ptr<sql::PreparedStatement> statement(connection->prepareStatement("SELECT ? + 1"));
    statement->setInt(1, 41);
    std::unique_ptr<sql::ResultSet> result(statement->executeQuery());
    if (!result->next() || result->getInt(1) != 42) return fail("jdbc prepared");
    std::printf("jdbc ok\n");
    return 0;
}
#endif

}  // namespace

int main() {
#ifdef MCPP_FEATURE_JDBC
    if (m::get_mysql_driver_instance()->getMajorVersion() != 26) return fail("jdbc driver version");
#endif
    if (!*env("MYSQL_TEST_HOST")) {
        if (*env("MYSQL_TEST_REQUIRE_SERVER")) return fail("no server");
        std::printf("ok (no server)\n");
        return 0;
    }
    try {
        // TLS first: the server then has the password cached for plaintext.
        if (int r = xdevapi("required")) return r;
        if (int r = xdevapi("disabled")) return r;
#ifdef MCPP_FEATURE_JDBC
        if (int r = jdbc()) return r;
#endif
    } catch (const mysqlx::Error& e) {
        std::printf("FAIL: %s\n", e.what());
        return 1;
#ifdef MCPP_FEATURE_JDBC
    } catch (const sql::SQLException& e) {
        std::printf("FAIL: %s\n", e.what());
        return 1;
#endif
    }
    std::printf("ok\n");
    return 0;
}
