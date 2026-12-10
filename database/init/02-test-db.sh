#!/bin/bash
# Runs once on first start of the PostGIS container.
# Creates the separate database used by pytest, with PostGIS enabled.
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<EOSQL
CREATE DATABASE road_safety_test;
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "road_safety_test" <<EOSQL
CREATE EXTENSION IF NOT EXISTS postgis;
EOSQL
