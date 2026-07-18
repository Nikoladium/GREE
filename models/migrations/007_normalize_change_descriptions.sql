UPDATE modificaciones_pendientes
SET descripcion = 'Cancelacion de reserva',
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')
WHERE tipo_cambio = 'cancelacion';

UPDATE modificaciones_pendientes
SET descripcion = 'Cambio a ' || COALESCE(
        NULLIF(json_extract(valores_nuevos, '$.evento_nombre'), ''),
        'Evento sin nombre'
    ),
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')
WHERE tipo_cambio = 'evento';

UPDATE modificaciones_pendientes
SET descripcion = 'Extras modificados',
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')
WHERE tipo_cambio = 'extras';
