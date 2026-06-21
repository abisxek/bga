// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title StrategyAudit
 * @notice On-chain immutable audit trail for EquiTrade AI signals.
 *         Every AI-generated trading signal is recorded here with a
 *         verifiable hash, enabling anyone to audit strategy decisions
 *         without trusting a centralised server.
 */
contract StrategyAudit {
    address public owner;
    bool public paused;

    struct Signal {
        uint256 timestamp;
        string  symbol;
        string  direction;   // "BUY" | "SELL" | "HOLD"
        uint8   confidence;  // 0-100
        string  topReasons;  // JSON array of plain-English SHAP reasons
        bytes32 dataHash;    // keccak256 of all fields — use to verify off-chain data
    }

    Signal[] private _signals;
    mapping(bytes32 => bool) public verifiedHashes;

    event SignalRecorded(
        uint256 indexed id,
        string  symbol,
        string  direction,
        uint8   confidence,
        bytes32 dataHash
    );
    event Paused(address indexed by);
    event Unpaused(address indexed by);

    error Unauthorized();
    error ContractPaused();
    error InvalidConfidence();

    modifier onlyOwner() {
        if (msg.sender != owner) revert Unauthorized();
        _;
    }

    modifier whenNotPaused() {
        if (paused) revert ContractPaused();
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    /**
     * @notice Record a new AI signal on-chain. Only callable by the contract owner (backend wallet).
     * @param symbol    Trading pair, e.g. "BTCUSDT"
     * @param direction "BUY", "SELL", or "HOLD"
     * @param confidence 0-100 confidence score
     * @param topReasons JSON string of top SHAP attributions in plain English
     * @param dataHash   keccak256 hash of all signal fields, pre-computed off-chain
     */
    function recordSignal(
        string calldata symbol,
        string calldata direction,
        uint8  confidence,
        string calldata topReasons,
        bytes32 dataHash
    ) external onlyOwner whenNotPaused {
        if (confidence > 100) revert InvalidConfidence();

        _signals.push(Signal({
            timestamp:  block.timestamp,
            symbol:     symbol,
            direction:  direction,
            confidence: confidence,
            topReasons: topReasons,
            dataHash:   dataHash
        }));

        verifiedHashes[dataHash] = true;

        emit SignalRecorded(_signals.length - 1, symbol, direction, confidence, dataHash);
    }

    /**
     * @notice Check whether a given data hash was ever recorded on-chain.
     *         Retail users can call this to independently verify any signal.
     */
    function verifySignal(bytes32 dataHash) external view returns (bool) {
        return verifiedHashes[dataHash];
    }

    function getSignalCount() external view returns (uint256) {
        return _signals.length;
    }

    function getSignal(uint256 id) external view returns (Signal memory) {
        return _signals[id];
    }

    function getRecentSignals(uint256 count) external view returns (Signal[] memory) {
        uint256 total = _signals.length;
        uint256 n = count > total ? total : count;
        Signal[] memory result = new Signal[](n);
        for (uint256 i = 0; i < n; i++) {
            result[i] = _signals[total - n + i];
        }
        return result;
    }

    function pause() external onlyOwner { paused = true; emit Paused(msg.sender); }
    function unpause() external onlyOwner { paused = false; emit Unpaused(msg.sender); }
    function transferOwnership(address newOwner) external onlyOwner { owner = newOwner; }
}
