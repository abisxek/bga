const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  const [deployer] = await hre.ethers.getSigners();
  console.log("Deploying StrategyAudit with account:", deployer.address);

  const StrategyAudit = await hre.ethers.getContractFactory("StrategyAudit");
  const contract = await StrategyAudit.deploy();
  await contract.waitForDeployment();

  const address = await contract.getAddress();
  console.log("StrategyAudit deployed to:", address);
  console.log("Sepolia Etherscan:", `https://sepolia.etherscan.io/address/${address}`);

  // Write address to backend .env (append CONTRACT_ADDRESS)
  const envPath = path.join(__dirname, "../../backend/.env");
  if (fs.existsSync(envPath)) {
    let env = fs.readFileSync(envPath, "utf8");
    if (env.includes("CONTRACT_ADDRESS=")) {
      env = env.replace(/CONTRACT_ADDRESS=.*/, `CONTRACT_ADDRESS=${address}`);
    } else {
      env += `\nCONTRACT_ADDRESS=${address}\n`;
    }
    fs.writeFileSync(envPath, env);
    console.log("Updated backend/.env with CONTRACT_ADDRESS");
  }
}

main().catch((e) => { console.error(e); process.exit(1); });
