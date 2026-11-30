pragma solidity 0.4.12;
contract Token { uint256 public totalSupply; function balanceOf(address _owner) constant returns (uint256 balance); function transfer(address _to, uint256 _value) returns (bool success); function transferFrom(address _from, address _to, uint256 _value) returns (bool success); function approve(address _spender, uint256 _value) returns (bool success); function allowance(address _owner, address _spender) constant returns (uint256 remaining); event Transfer(address indexed _from, address indexed _to, uint256 _value); event Approval(address indexed _owner, address indexed _spender, uint256 _value); } contract StandardToken is Token { function transfer(address _to, uint256 _value) returns (bool success) { if (balances[msg.sender] >= _value && _value > 0) { balances[msg.sender] -= _value; balances[_to] += _value; Transfer(msg.sender, _to, _value); return true; } else { return false; } } function transferFrom(address _from, address _to, uint256 _value) returns (bool success) { if (balances[_from] >= _value && allowed[_from][msg.sender] >= _value && _value > 0) { balances[_to] += _value; balances[_from] -= _value; allowed[_from][msg.sender] -= _value; Transfer(_from, _to, _value); return true; } else { return false; } } function balanceOf(address _owner) constant returns (uint256 balance) { return balances[_owner]; } function approve(address _spender, uint256 _value) returns (bool success) { allowed[msg.sender][_spender] = _value; Approval(msg.sender, _spender, _value); return true; } function allowance(address _owner, address _spender) constant returns (uint256 remaining) { return allowed[_owner][_spender]; } mapping (address => uint256) balances; mapping (address => mapping (address => uint256)) allowed; } contract SafeMath { function safeAdd(uint256 x, uint256 y) internal returns(uint256) { uint256 z = x + y; assert((z >= x) && (z >= y)); return z; } function safeSubtract(uint256 x, uint256 y) internal returns(uint256) { assert(x >= y); uint256 z = x - y; return z; } function safeMult(uint256 x, uint256 y) internal returns(uint256) { uint256 z = x * y; assert((x == 0)||(z/x == y)); return z; } }

contract BAToken is StandardToken, SafeMath {
    string public constant name = "Basic Attention Token";
    string public constant symbol = "BAT";
    uint8 public constant decimals = 18;
    string public version = "0.9";
    address public ethFundDeposit;       
    address public batFundDeposit;       
    bool public isFunding;               
    uint256 public fundingStartBlock;
    uint256 public fundingEndBlock;
    uint256 public batFund = 300 * 10**24;    
    uint256 public constant tokenExchangeRate = 4000;  
    uint256 public constant tokenCreationCap =  1000 * 10**24; 
    uint256 public constant tokenCreationMin =  490 * 10**24; 
    event LogRefund(address indexed to, uint256 value);
    function BAToken(
        address _ethFundDeposit,
        address _batFundDeposit,
        uint256 _fundingStartBlock,
        uint256 _fundingEndBlock)
    {
      isFunding = true;                       
      ethFundDeposit = _ethFundDeposit;
      batFundDeposit = _batFundDeposit;
      fundingStartBlock = _fundingStartBlock;
      fundingEndBlock = _fundingEndBlock;
      totalSupply = batFund;
      balances[batFundDeposit] = batFund;     
    }
    function createTokens() payable external {
      if (!isFunding) throw;
      if (block.number < fundingStartBlock) throw;
      if (block.number > fundingEndBlock) throw;
      if (msg.value == 0) throw;
      uint256 tokens = safeMult(msg.value, tokenExchangeRate);  
      uint256 tmpSupply = safeAdd(totalSupply, tokens);
      if(tokenCreationCap >= tmpSupply) {     
        totalSupply += tokens;
        balances[msg.sender] += tokens;
        Transfer(0, msg.sender, tokens);  
      } else {
        throw;                            
      }
    }
    function finalize() external {
      if (!isFunding) throw;
      if (msg.sender != ethFundDeposit) throw;  
      if ((block.number <= fundingEndBlock ||
           totalSupply < tokenCreationMin) &&
          totalSupply < tokenCreationCap) throw;
      isFunding = false;
      if(!ethFundDeposit.send(this.balance)) throw;   
    }
    function refund() external {
      if(!isFunding) throw;                        
      if (block.number <= fundingEndBlock) throw;  
      if(totalSupply >= tokenCreationMin) throw;   
      var batVal = balances[msg.sender];
      if (batVal == 0) throw;
      balances[msg.sender] = 0;
      totalSupply -= batVal;
      var ethVal = batVal / tokenExchangeRate;
      LogRefund(msg.sender, ethVal);
      if (!msg.sender.send(ethVal)) throw;        
    }
}