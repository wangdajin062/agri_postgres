import hashlib
import json
from datetime import datetime
from typing import Optional


class BlockchainService:
    """Simulated consortium blockchain for immutable traceability records."""

    GENESIS_HASH = "0000000000000000000000000000000000000000000000000000000000000000"

    @staticmethod
    def compute_hash(block_index: int, previous_hash: str, data: dict, timestamp: str) -> str:
        content = json.dumps(
            {"index": block_index, "prev": previous_hash, "data": data, "ts": timestamp},
            sort_keys=True,
        )
        return hashlib.sha256(content.encode()).hexdigest()

    @staticmethod
    def build_block(
        batch_id: str,
        data: dict,
        previous_hash: Optional[str],
        block_index: int,
    ) -> dict:
        previous_hash = previous_hash or BlockchainService.GENESIS_HASH
        timestamp = datetime.utcnow().isoformat()
        block_hash = BlockchainService.compute_hash(block_index, previous_hash, data, timestamp)
        return {
            "index": block_index,
            "batch_id": batch_id,
            "timestamp": timestamp,
            "data": data,
            "previous_hash": previous_hash,
            "hash": block_hash,
        }

    @staticmethod
    def verify_chain(blocks: list[dict]) -> bool:
        for i, block in enumerate(blocks):
            expected_hash = BlockchainService.compute_hash(
                block["index"],
                block["previous_hash"],
                block["data"],
                block["timestamp"],
            )
            if block["hash"] != expected_hash:
                return False
            if i > 0 and block["previous_hash"] != blocks[i - 1]["hash"]:
                return False
        return True

    @staticmethod
    def build_compliance_status(export_market: str) -> dict:
        markets = {
            "EU": {"EU_GAP": True, "EU_Organic": False, "Pesticide_Residue": True, "HACCP": True},
            "US": {"FDA_FSMA_204": True, "USDA_Grade_A": True, "Pesticide_MRL": True},
            "JP": {"JAS_Standard": True, "Positive_List": True},
            "CN": {"GB_Standard": True, "Green_Food": True},
        }
        return markets.get(export_market, {"General_Compliance": True})