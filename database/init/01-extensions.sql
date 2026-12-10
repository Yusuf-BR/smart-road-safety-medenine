-- Runs once on first start of the PostGIS container.
-- Geometries are stored in WGS84 (EPSG:4326).
CREATE EXTENSION IF NOT EXISTS postgis;
