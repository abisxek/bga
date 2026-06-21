const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("StrategyAudit", function () {
  let contract, owner, other;

  beforeEach(async () => {
    [owner, other] = await ethers.getSigners();
    const Factory = await ethers.getContractFactory("StrategyAudit");
    contract = await Factory.deploy();
  });

  it("deploys with correct owner", async () => {
    expect(await contract.owner()).to.equal(owner.address);
  });

  it("records a signal and emits event", async () => {
    const hash = ethers.keccak256(ethers.toUtf8Bytes("test-signal"));
    await expect(
      contract.recordSignal("BTCUSDT", "BUY", 82, '["RSI oversold"]', hash)
    ).to.emit(contract, "SignalRecorded").withArgs(0, "BTCUSDT", "BUY", 82, hash);

    expect(await contract.getSignalCount()).to.equal(1);
    const sig = await contract.getSignal(0);
    expect(sig.symbol).to.equal("BTCUSDT");
    expect(sig.direction).to.equal("BUY");
    expect(sig.confidence).to.equal(82);
  });

  it("verifies a recorded hash", async () => {
    const hash = ethers.keccak256(ethers.toUtf8Bytes("audit-hash"));
    await contract.recordSignal("ETHUSDT", "SELL", 75, '["RSI overbought"]', hash);
    expect(await contract.verifySignal(hash)).to.be.true;
    expect(await contract.verifySignal(ethers.keccak256(ethers.toUtf8Bytes("fake")))).to.be.false;
  });

  it("blocks non-owner from recording", async () => {
    const hash = ethers.keccak256(ethers.toUtf8Bytes("x"));
    await expect(
      contract.connect(other).recordSignal("SOLUSDT", "BUY", 60, "[]", hash)
    ).to.be.revertedWithCustomError(contract, "Unauthorized");
  });

  it("rejects confidence > 100", async () => {
    const hash = ethers.keccak256(ethers.toUtf8Bytes("y"));
    await expect(
      contract.recordSignal("BNBUSDT", "BUY", 101, "[]", hash)
    ).to.be.revertedWithCustomError(contract, "InvalidConfidence");
  });

  it("pauses and unpauses", async () => {
    await contract.pause();
    const hash = ethers.keccak256(ethers.toUtf8Bytes("z"));
    await expect(
      contract.recordSignal("BTCUSDT", "HOLD", 50, "[]", hash)
    ).to.be.revertedWithCustomError(contract, "ContractPaused");
    await contract.unpause();
    await expect(contract.recordSignal("BTCUSDT", "HOLD", 50, "[]", hash)).to.not.be.reverted;
  });

  it("getRecentSignals returns correct slice", async () => {
    for (let i = 0; i < 5; i++) {
      const hash = ethers.keccak256(ethers.toUtf8Bytes(`signal-${i}`));
      await contract.recordSignal("BTCUSDT", "BUY", 70, "[]", hash);
    }
    const recent = await contract.getRecentSignals(3);
    expect(recent.length).to.equal(3);
  });
});
