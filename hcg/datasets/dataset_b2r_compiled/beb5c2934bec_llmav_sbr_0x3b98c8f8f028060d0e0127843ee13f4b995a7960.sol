/**
 *Submitted for verification at Etherscan.io on 2017-09-27
*/

pragma solidity 0.4.12;
contract Token{
    // Total token supply. For this public variable, Solidity automatically generates the getter totalSupply().
    uint256 public totalSupply;

    /// Get the number of tokens held by _owner. 
    function balanceOf(address _owner) constant returns (uint256 balance);

    // Transfer _value tokens from the caller to _to.
    function transfer(address _to, uint256 _value) returns (bool success);

    // Transfer _value tokens from _from to _to in conjunction with approve.
    function transferFrom(address _from, address _to, uint256 _value) returns   
    (bool success);

    // The caller sets the amount that _spender may transfer from the caller's account to _value tokens.
    function approve(address _spender, uint256 _value) returns (bool success);

    // Get the number of tokens that _spender may transfer from _owner.
    function allowance(address _owner, address _spender) constant returns 
    (uint256 remaining);

    // This event must be emitted when a transfer occurs. 
    event Transfer(address indexed _from, address indexed _to, uint256 _value);

    // This event must be emitted when approve(address _spender, uint256 _value) succeeds.
    event Approval(address indexed _owner, address indexed _spender, uint256 
    _value);
}

contract StandardToken is Token {
    function transfer(address _to, uint256 _value) returns (bool success) {
        // By default, totalSupply does not exceed the maximum value (2^256 - 1).
        // If new tokens are minted over time, the following statement can prevent overflow.
        //require(balances[msg.sender] >= _value && balances[_to] + _value >balances[_to]);
        require(balances[msg.sender] >= _value);
        balances[msg.sender] -= _value;// Subtract _value tokens from the caller's balance.
        balances[_to] += _value;// Add _value tokens to the recipient's balance.
        Transfer(msg.sender, _to, _value);// Emit the token transfer event.
        return true;
    }
    function transferFrom(address _from, address _to, uint256 _value) returns (bool success) {
        //require(balances[_from] >= _value && allowed[_from][msg.sender] >= _value && balances[_to] + _value > balances[_to]);
        require((balances[_from] >= _value) && (allowed[_from][msg.sender] >=  _value));
        balances[_to] += _value;// Add _value tokens to the recipient's balance.
        balances[_from] -= _value;// Subtract _value tokens from the balance of _from.
        allowed[_from][msg.sender] -= _value;// Reduce the caller's allowance to transfer tokens from _from by _value.
        Transfer(_from, _to, _value);// Emit the token transfer event.
        return true;
    }
    // Query the balance.
    function balanceOf(address _owner) constant returns (uint256 balance) {
        return balances[_owner];
    }
    // Authorize _spender to transfer _value tokens from the caller's account.
    function approve(address _spender, uint256 _value) returns (bool success)   
    {
        allowed[msg.sender][_spender] = _value;
        Approval(msg.sender, _spender, _value);
        return true;
    }
    function allowance(address _owner, address _spender) constant returns (uint256 remaining) {
      return allowed[_owner][_spender];// Number of tokens that _spender may transfer from _owner.
    }

    mapping (address => uint256) balances;
    mapping (address => mapping (address => uint256)) allowed;
}

contract ACNStandardToken is StandardToken { 

    /* Public variables of the token */
    string public name;                   // Name, e.g., Simon Bucks.
    uint8 public decimals;               // Maximum number of decimal places to display. With 3 decimal places, 1 token equals 1000 base units, so 0.980 SBX equals 980 base units. This is analogous to the relationship between wei and ether.
    string public symbol;               // Token symbol, e.g., SBX.
    string public version = 'H0.1';    // Version

    function ACNStandardToken(uint256 _initialAmount, string _tokenName, uint8 _decimalUnits, string _tokenSymbol) {
        balances[msg.sender] = _initialAmount; // Assign the initial token supply to the caller.
        totalSupply = _initialAmount;         // Set the initial supply.
        name = _tokenName;                   // Token name
        decimals = _decimalUnits;           // Number of decimal places
        symbol = _tokenSymbol;             // Token symbol
    }

    /* Approves and then calls the receiving contract */
    
    function approveAndCall(address _spender, uint256 _value, bytes _extraData) returns (bool success) {
        allowed[msg.sender][_spender] = _value;
        Approval(msg.sender, _spender, _value);
        //call the receiveApproval function on the contract you want to be notified. This crafts the function signature manually so one doesn't have to include a contract in here just for this.
        //receiveApproval(address _from, uint256 _value, address _tokenContract, bytes _extraData)
        //it is assumed that when does this that the call *should* succeed, otherwise one would use vanilla approve instead.
        require(_spender.call(bytes4(bytes32(sha3("receiveApproval(address,uint256,address,bytes)"))), msg.sender, _value, this, _extraData));
        return true;
    }

}