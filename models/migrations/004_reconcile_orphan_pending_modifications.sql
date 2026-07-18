UPDATE modificaciones_pendientes
SET estado = 'obsoleta',
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')
WHERE estado = 'pendiente'
  AND deleted_at IS NULL
  AND EXISTS (
      SELECT 1
      FROM reservas
      WHERE reservas.id = modificaciones_pendientes.reserva_id
        AND reservas.deleted_at IS NOT NULL
  );
