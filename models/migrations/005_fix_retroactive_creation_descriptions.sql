UPDATE modificaciones_pendientes
SET descripcion = 'Nueva reserva retrospectiva pendiente de aprobacion',
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')
WHERE tipo_cambio = 'creacion'
  AND fecha_reserva < date('now')
  AND (
      descripcion LIKE '%poca antelacion%'
      OR descripcion LIKE '%aviso corto%'
  );
