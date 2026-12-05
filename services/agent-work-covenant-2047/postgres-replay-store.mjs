// Review-only PostgreSQL adapter. Inject a trusted pg-compatible pool with a dedicated
// restricted writer login. A successful claim is returned only after acknowledged COMMIT.
export function createPostgresReplayStore(pool) {
  if (!pool || typeof pool.connect !== 'function') throw Error('replay_pool_required');
  return async function reserveReplayKey(key, expiry) {
    if (typeof key !== 'string' || !/^[a-f0-9]{64}$/.test(key) ||
        typeof expiry !== 'string' || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(expiry) ||
        !Number.isFinite(Date.parse(expiry)) ||
        new Date(Date.parse(expiry)).toISOString().replace('.000Z','Z') !== expiry) throw Error('invalid_replay_claim');
    const client=await pool.connect();
    let reusable=false;
    try {
      const started=await client.query('BEGIN');
      if (started?.command!=='BEGIN') throw Error('replay_begin_unconfirmed');
      const timeout=await client.query("SET LOCAL statement_timeout = '5s'");
      if (timeout?.command!=='SET') throw Error('replay_timeout_unconfirmed');
      const durability=await client.query("SET LOCAL synchronous_commit = 'on'");
      if (durability?.command!=='SET') throw Error('replay_durability_unconfirmed');
      const result=await client.query('SELECT ae_replay_private.reserve($1::text,$2::timestamptz) AS reserved',[key,expiry]);
      if (result?.command!=='SELECT' || !Array.isArray(result.rows) || result.rows.length!==1 || typeof result.rows[0]?.reserved!=='boolean') throw Error('invalid_replay_store_response');
      const committed=await client.query('COMMIT');
      if (committed?.command!=='COMMIT') throw Error('replay_commit_unconfirmed');
      reusable=true;
      return result.rows[0].reserved;
    } catch(error) {
      try {await client.query('ROLLBACK');} catch {}
      throw error;
    } finally {
      // Destroy a connection after failure; an ambiguous commit must never be accepted.
      client.release(!reusable);
    }
  };
}
