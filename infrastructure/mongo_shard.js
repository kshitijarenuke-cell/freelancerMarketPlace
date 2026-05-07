/**
 * mongo_shard.js — MongoDB Sharding Setup for FreelanceHub
 *
 * Purpose:
 *   Configure MongoDB sharding to horizontally scale the database
 *   as user and project data grows.
 *
 * Sharding Strategy:
 *   - users      collection → sharded by user_id (hashed)
 *   - projects   collection → sharded by project_id (hashed)
 *   - bids       collection → sharded by project_id (range, co-locate with projects)
 *   - messages   collection → sharded by sender_id (hashed, for messaging scale)
 *   - contracts  collection → sharded by client_id (hashed)
 *   - payments   collection → sharded by contract_id (hashed)
 *   - reviews    collection → sharded by reviewee_id (hashed)
 *
 * Why hashed sharding?
 *   Hashed sharding distributes documents evenly across shards,
 *   preventing "hotspot" shards that would occur with sequential IDs.
 *   Since our IDs are UUIDs (random), hashed is ideal.
 *
 * Prerequisites:
 *   1. A MongoDB sharded cluster with:
 *      - 1 Config Server Replica Set (CSRS)
 *      - 2+ Shard Replica Sets
 *      - 1 mongos router
 *   2. Connect to mongos before running this script
 *
 * Run:
 *   mongosh --host localhost:27017 mongo_shard.js
 *
 * Production cluster setup:
 *   Config servers: configsvr1:27019, configsvr2:27019, configsvr3:27019
 *   Shard 1:        shard1a:27018, shard1b:27018
 *   Shard 2:        shard2a:27018, shard2b:27018
 *   mongos:         mongos:27017
 */

// -------------------------------------------------------
// Step 1: Enable sharding on the freelancehub database
// -------------------------------------------------------
sh.enableSharding("freelancehub");
print("✅ Sharding enabled on database: freelancehub");

// -------------------------------------------------------
// Step 2: Create indexes BEFORE sharding
// MongoDB requires an index on the shard key before sharding.
// -------------------------------------------------------

// Users collection index
db.getSiblingDB("freelancehub").users.createIndex({ user_id: "hashed" });

// Projects collection indexes
db.getSiblingDB("freelancehub").projects.createIndex({ project_id: "hashed" });
db.getSiblingDB("freelancehub").projects.createIndex({ status: 1, category: 1 });  // Query optimisation

// Bids collection index
db.getSiblingDB("freelancehub").bids.createIndex({ project_id: 1 });

// Messages collection index
db.getSiblingDB("freelancehub").messages.createIndex({ sender_id: "hashed" });
db.getSiblingDB("freelancehub").messages.createIndex(
  { sender_id: 1, receiver_id: 1, timestamp: -1 }  // Conversation query
);

// Contracts collection index
db.getSiblingDB("freelancehub").contracts.createIndex({ client_id: "hashed" });

// Payments collection index
db.getSiblingDB("freelancehub").payments.createIndex({ contract_id: "hashed" });

// Reviews collection index
db.getSiblingDB("freelancehub").reviews.createIndex({ reviewee_id: "hashed" });

print("✅ All shard key indexes created");

// -------------------------------------------------------
// Step 3: Shard each collection
// -------------------------------------------------------

// --- users: hashed on user_id ---
// All user lookups use user_id → even distribution across shards
sh.shardCollection("freelancehub.users", { user_id: "hashed" });
print("✅ Sharded: users → user_id (hashed)");

// --- projects: hashed on project_id ---
// Projects are accessed individually by ID and in bulk searches
sh.shardCollection("freelancehub.projects", { project_id: "hashed" });
print("✅ Sharded: projects → project_id (hashed)");

// --- bids: range sharded on project_id ---
// Bids are always queried by project_id → co-locate with parent project data
// Range sharding groups bids for the same project on the same shard
sh.shardCollection("freelancehub.bids", { project_id: 1 });
print("✅ Sharded: bids → project_id (range) — co-located with projects");

// --- messages: hashed on sender_id ---
// High-volume collection — hashed for max write distribution
// Note: conversation queries need both sender_id AND receiver_id,
// so a compound query will scatter across shards (acceptable for messaging scale)
sh.shardCollection("freelancehub.messages", { sender_id: "hashed" });
print("✅ Sharded: messages → sender_id (hashed) — high write distribution");

// --- contracts: hashed on client_id ---
sh.shardCollection("freelancehub.contracts", { client_id: "hashed" });
print("✅ Sharded: contracts → client_id (hashed)");

// --- payments: hashed on contract_id ---
sh.shardCollection("freelancehub.payments", { contract_id: "hashed" });
print("✅ Sharded: payments → contract_id (hashed)");

// --- reviews: hashed on reviewee_id ---
sh.shardCollection("freelancehub.reviews", { reviewee_id: "hashed" });
print("✅ Sharded: reviews → reviewee_id (hashed)");

// -------------------------------------------------------
// Step 4: Add shards to the cluster
// Replace hostnames with actual shard replica set addresses
// -------------------------------------------------------

// In production, add shards like this:
// sh.addShard("shard1/shard1a:27018,shard1b:27018");
// sh.addShard("shard2/shard2a:27018,shard2b:27018");

// -------------------------------------------------------
// Step 5: Verify sharding status
// -------------------------------------------------------
printjson(sh.status());

print("\n🎉 MongoDB sharding configuration complete!");
print("   Users    → sharded by user_id    (hashed)");
print("   Projects → sharded by project_id (hashed)");
print("   Bids     → sharded by project_id (range)");
print("   Messages → sharded by sender_id  (hashed) ← high-traffic");
print("   Contracts→ sharded by client_id  (hashed)");
print("   Payments → sharded by contract_id(hashed)");
print("   Reviews  → sharded by reviewee_id(hashed)");
