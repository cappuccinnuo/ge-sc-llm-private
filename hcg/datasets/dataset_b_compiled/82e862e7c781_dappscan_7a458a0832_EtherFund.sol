pragma solidity 0.4.16;
contract IOwned { function owner() public constant returns (address) {} function transferOwnership(address _newOwner) public; } contract Owned is IOwned { address public owner; function Owned() public { owner = msg.sender; } modifier ownerOnly { require(msg.sender == owner); _; } function transferOwnership(address _newOwner) public ownerOnly { require(_newOwner != owner); owner = _newOwner; } } contract SafeMath { function safeAdd(uint256 a, uint256 b) internal pure returns (uint256) { require(a+b >= a); return a+b; } function safeSub(uint256 a, uint256 b) internal pure returns (uint256) { require(a >= b); return a - b; } function safeMult(uint256 x, uint256 y) internal pure returns(uint256) { uint256 z = x * y; require((x == 0) || (z / x == y)); return z; } function safeDiv(uint256 x, uint256 y) internal pure returns (uint256) { require(y != 0); return x / y; } } contract IFund { function etherBalanceOf(address receiver) public constant returns (uint balance) {receiver;balance;} function withdraw(uint amount) public; function withdrawTo(address to, uint amount) public; }


contract EtherFund is Owned, SafeMath, IFund {
    event EtherWithdrawn(address indexed receiver, address indexed to, uint256 amount);
    event EtherReceived(address indexed sender, uint256 amount);
    event ReceiverChanged(address indexed oldOne, address indexed newOne);
    event ShareChanged(address indexed receiver, uint16 share);
    mapping (address => uint16) public sharePermille;
    mapping (address => uint256) public etherBalance;
    uint public lastBalance;
    mapping (address => uint256) public lastSumDeposits;
    uint public sumDeposits;    
    function EtherFund(address receiver1, uint16 share1, address receiver2, uint16 share2) {
        require(share1 + share2 == 1000);
        sharePermille[receiver1] = share1;
        sharePermille[receiver2] = share2;
        ShareChanged(receiver1, share1);
        ShareChanged(receiver2, share2);
    }
    function () payable {
        EtherReceived(msg.sender, msg.value);
    }
    function migrate(address newFund) public ownerOnly {
        newFund.transfer(this.balance);
    }
    function copyStateFor(EtherFund otherFund, address receiver) public ownerOnly {
        sharePermille[receiver] = otherFund.sharePermille(receiver);
        etherBalance[receiver] = otherFund.etherBalance(receiver);
        lastSumDeposits[receiver] = otherFund.lastSumDeposits(receiver);
        lastBalance = otherFund.lastBalance();
        sumDeposits = otherFund.sumDeposits();
    }
    function deposits() public constant returns (uint) {
        return safeAdd(sumDeposits, safeSub(this.balance, lastBalance));
    }
    function etherBalanceOf(address receiver) public constant returns (uint) {
        return safeAdd(etherBalance[receiver], claimableEther(receiver));
    }   
    function withdraw(uint amount) public {
        withdrawTo(msg.sender, amount);
    }
    function withdrawTo(address to, uint amount) public {
        update(msg.sender);
        require(amount <= etherBalance[msg.sender]);
        etherBalance[msg.sender] = safeSub(etherBalance[msg.sender], amount);
        lastBalance = safeSub(lastBalance, amount);
        EtherWithdrawn(msg.sender, to, amount);
        to.transfer(amount);        
    }    
    function changeReceiver(address oldReceiver, address newReceiver) 
        public
        ownerOnly
    {
        sharePermille[newReceiver] = sharePermille[oldReceiver];
        sharePermille[oldReceiver] = 0;
        etherBalance[newReceiver] = etherBalance[oldReceiver];
        etherBalance[oldReceiver] = 0;
        lastSumDeposits[newReceiver] = lastSumDeposits[oldReceiver];
        lastSumDeposits[oldReceiver] = 0;
        ReceiverChanged(oldReceiver, newReceiver);
    }
    function changeShares(address receiver1, uint16 share1, address receiver2, uint16 share2)
        public 
        ownerOnly
    {
        require(share1 + share2 == sharePermille[receiver1] + sharePermille[receiver2]);
        update(receiver1);
        update(receiver2);
        sharePermille[receiver1] = share1;
        sharePermille[receiver2] = share2;
        ShareChanged(receiver1, share1);
        ShareChanged(receiver2, share2);        
    }
    function changeShares3(address receiver1, uint16 share1, address receiver2, uint16 share2, address receiver3, uint16 share3)
        public 
        ownerOnly
    {
        require(share1 + share2 + share3 == sharePermille[receiver1] + sharePermille[receiver2] + sharePermille[receiver3]);
        update(receiver1);
        update(receiver2);
        update(receiver3);
        sharePermille[receiver1] = share1;
        sharePermille[receiver2] = share2;
        sharePermille[receiver3] = share3;
        ShareChanged(receiver1, share1);
        ShareChanged(receiver2, share2);
        ShareChanged(receiver3, share3);
    }
    function update(address receiver) internal {
        if (lastBalance != this.balance) {
            sumDeposits = deposits();  
            lastBalance = this.balance;  
        }
        etherBalance[receiver] = etherBalanceOf(receiver);
        lastSumDeposits[receiver] = sumDeposits;
    }
    function claimableEther(address receiver) internal constant returns (uint256) {
        return safeSub(deposits(), lastSumDeposits[receiver]) * sharePermille[receiver] / 1000;
    }
}