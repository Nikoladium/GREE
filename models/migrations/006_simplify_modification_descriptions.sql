UPDATE modificaciones_pendientes
SET descripcion = CASE
        WHEN descripcion LIKE 'Nueva reserva retrospectiva%'
            THEN 'Nueva reserva retrospectiva'
        WHEN descripcion LIKE 'Nueva reserva con poca antelacion%'
            THEN 'Nueva reserva con poca antelacion'
        WHEN tipo_cambio = 'cancelacion'
            THEN 'Cancelacion de reserva: ' || COALESCE(
                NULLIF(json_extract(valores_anteriores, '$.evento_nombre'), ''),
                'Evento sin nombre'
            )
        ELSE descripcion
    END,
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')
WHERE descripcion LIKE '%pendiente de aprobacion%'
   OR tipo_cambio = 'cancelacion';
