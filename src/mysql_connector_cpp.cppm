// mcpplibs.mwrap.mysql_connector_cpp — MySQL Connector/C++ 26.7.0 as C++ modules.
// Every exported declaration is the connector's own (mysqlx::, mysqlx_*, sql::),
// unchanged. The library is compat.mysql-connector-cpp.
export module mcpplibs.mwrap.mysql_connector_cpp;

export import mcpplibs.mwrap.mysql_connector_cpp.devapi;
export import mcpplibs.mwrap.mysql_connector_cpp.xapi;
export import mcpplibs.mwrap.mysql_connector_cpp.macros;
#ifdef MCPP_FEATURE_JDBC
export import mcpplibs.mwrap.mysql_connector_cpp.jdbc;
#endif
