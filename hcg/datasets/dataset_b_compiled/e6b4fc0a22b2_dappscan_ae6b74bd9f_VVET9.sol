pragma solidity ^0.8.0;
interface IStakingModel { function vetBalance(address addr) external view returns (uint256 amount); function vthoBalance(address addr) external view returns (uint256 amount); } contract StakingModel is IStakingModel { struct User { uint104 balance; uint104 energy; uint48 lastUpdatedTime; } mapping(address => User) private users; modifier restrict(uint256 amount) { require(amount <= type(uint104).max, "value should <= type(uint104).max"); _; } function addVET(address addr, uint256 amount) restrict(amount) internal { _update(addr); users[addr].balance += uint104(amount); } function removeVET(address addr, uint256 amount) restrict(amount) internal { _update(addr); require(users[addr].balance >= uint104(amount), "insuffcient vet"); users[addr].balance -= uint104(amount); } function vetBalance(address addr) public override view returns (uint256 amount) { return users[addr].balance; } function addVTHO(address addr, uint256 amount) restrict(amount) internal { _update(addr); users[addr].energy += uint104(amount); } function removeVTHO(address addr, uint256 amount) restrict(amount) internal { _update(addr); require(users[addr].energy >= uint104(amount), "insuffcient vtho"); users[addr].energy -= uint104(amount); } function vthoBalance(address addr) public override view returns (uint256 amount) { User memory user = users[addr]; if (user.lastUpdatedTime == 0) { return 0; } return user.energy + calculateVTHO(user.lastUpdatedTime, uint48(block.timestamp), user.balance); } function _update(address addr) internal { uint48 currentTime = uint48(block.timestamp); if (users[addr].lastUpdatedTime > 0) { assert(users[addr].lastUpdatedTime <= currentTime); users[addr].energy += calculateVTHO( users[addr].lastUpdatedTime, currentTime, users[addr].balance ); } users[addr].lastUpdatedTime = currentTime; } function calculateVTHO( uint48 t1, uint48 t2, uint104 vetAmount ) public pure returns (uint104 vtho) { require(t1 <= t2, "t1 should be <= t2"); return ((vetAmount * 5) / (10**9)) * (t2 - t1); } } interface IEnergy { function balanceOf(address _owner) external view returns(uint256); function transfer(address _to, uint256 _amount) external returns(bool); } interface IVthoClaimable { function claimVTHO(address to, uint256 amount) external returns (bool); }


contract VVET9 is StakingModel, IVthoClaimable {
    string public name = "Veiled VET";
    string public symbol = "VVET";
    uint8 public decimals = 18;
    event Approval(address indexed src, address indexed guy, uint256 wad);
    event Transfer(address indexed src, address indexed dst, uint256 wad);
    event Deposit(address indexed dst, uint256 wad);
    event Withdrawal(address indexed src, uint256 wad);
    mapping(address => mapping(address => uint256)) public allowance;
    receive() external payable {
        deposit();
    }
    function deposit() public payable {
        addVET(msg.sender, msg.value);
        emit Deposit(msg.sender, msg.value);
    }
    function withdraw(uint256 wad) public {
        require(vetBalance(msg.sender) >= wad);
        removeVET(msg.sender, wad);
        payable(msg.sender).transfer(wad);
        emit Withdrawal(msg.sender, wad);
    }
    function balanceOf(address guy) public view returns (uint256) {
        return vetBalance(guy);
    }
    function totalSupply() public view returns (uint256) {
        return address(this).balance;
    }
    function approve(address guy, uint256 wad) public returns (bool) {
        allowance[msg.sender][guy] = wad;
        emit Approval(msg.sender, guy, wad);
        return true;
    }
    function transfer(address dst, uint256 wad) public returns (bool) {
        return transferFrom(msg.sender, dst, wad);
    }
    function transferFrom(
        address src,
        address dst,
        uint256 wad
    ) public returns (bool) {
        require(vetBalance(src) >= wad);
        if (
            src != msg.sender && allowance[src][msg.sender] != type(uint256).max
        ) {
            require(allowance[src][msg.sender] >= wad);
            allowance[src][msg.sender] -= wad;
        }
        removeVET(src, wad);
        addVET(dst, wad);
        emit Transfer(src, dst, wad);
        return true;
    }
    address constant energyContractAddress = 0x0000000000000000000000000000456E65726779;
    function claimVTHO(address to, uint256 amount) public override returns (bool) {
        removeVTHO(msg.sender, amount);
        IEnergy(energyContractAddress).transfer(to, amount);
        return true;
    }
}