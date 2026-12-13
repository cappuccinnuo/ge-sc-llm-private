pragma solidity 0.4.24;

interface tokenRecipient { function receiveApproval(address _from, uint256 _value, address _token, bytes _extraData) external; }



contract SIMAT {
    /* Public variables */
    string public name; // Token name
    string public symbol; // Token symbol, e.g., '$'.
    uint8 public decimals = 18;  // Number of decimal places used to display token amounts. As with ether, the default is 18.
    uint256 public totalSupply; // Total token supply

    /* Mapping that records all account balances */
    mapping (address => uint256) public balanceOf;
    mapping (address => mapping (address => uint256)) public allowance;

    /* Define on-chain events to notify clients. */
    event Transfer(address indexed from, address indexed to, uint256 value);  // Token transfer notification
    event Burn(address indexed from, uint256 value);  // Event indicating a reduction in the user's balance

    /* Initialize the contract and allocate the entire initial token supply to its creator.
     * @param initialSupply Total number of tokens.
     * @param tokenName Token name.
     * @param tokenSymbol Token symbol.
     */
    function SIMAT(uint256 initialSupply, string tokenName, string tokenSymbol) public {

        // Initialize the total supply.
        totalSupply = initialSupply * 10 ** uint256(decimals);    // One ether equals 10^18 wei, so decimals defaults to 18.

        // Credit the specified account with the entire initial supply as a reward for creating the contract.
        balanceOf[msg.sender] = totalSupply;

        name = tokenName;
        symbol = tokenSymbol;

    }


    /**
     * This nonpublic function transfers tokens between accounts.
     * @param  _from address Address sending the tokens.
     * @param  _to address Address receiving the tokens.
     * @param  _value uint256 Number of tokens to receive.
     */
    function _transfer(address _from, address _to, uint256 _value) internal {

      // Prevent transfers to 0x0.
      require(_to != 0x0);

      // Check that the sender has sufficient funds.
      require(balanceOf[_from] >= _value);

      // Check for overflow.
      require(balanceOf[_to] + _value > balanceOf[_to]);

      // Save the combined balance for the subsequent check.
      uint previousBalances = balanceOf[_from] + balanceOf[_to];

      // Deduct the transfer amount from the sender's balance.
      balanceOf[_from] -= _value;

      // Add the same amount to the recipient's balance.
      balanceOf[_to] += _value;

      // Notify all clients monitoring the transaction.
      Transfer(_from, _to, _value);

      // Check that the combined balance of both parties is unchanged after the transfer.
      assert(balanceOf[_from] + balanceOf[_to] == previousBalances);

    }

    /**
     * Transfer tokens from the caller's account to another account.
     * @param  _to address Address receiving the tokens.
     * @param  _value uint256 Number of tokens to receive.
     */
    function transfer(address _to, uint256 _value) public {
        _transfer(msg.sender, _to, _value);
    }

    /**
     * Transfer tokens from a specified account to another account.
     *
     * The call checks the configured spending limit.
     *
     * @param  _from address Sender address.
     * @param  _to address Recipient address.
     * @param  _value uint256 Number of tokens to transfer.
     * @return success        Whether the transfer succeeded.
     */
    function transferFrom(address _from, address _to, uint256 _value) public returns (bool success){
        // Check that the sender has sufficient funds.
        require(_value <= allowance[_from][msg.sender]);   // Check allowance

        allowance[_from][msg.sender] -= _value;

        _transfer(_from, _to, _value);

        return true;
    }

    /**
     * Set the maximum amount the account may spend.
     *
     * A spending limit helps mitigate the risk of excessive payments by smart contracts.
     *
     * @param _spender Address of the spending account.
     * @param _value Amount.
     */
    function approve(address _spender, uint256 _value) public returns (bool success) {
        allowance[msg.sender][_spender] = _value;
        return true;
    }

    /**
     * Set the maximum amount the account may spend.
     *
     * A spending limit helps mitigate the risk of excessive payments. A time parameter can support additional operations in tokenRecipient.
     *
     * @param _spender Address of the spending account.
     * @param _value Amount.
     * @param _extraData Time of the operation.
     */
    function approveAndCall(address _spender, uint256 _value, bytes _extraData) public returns (bool success) {
        tokenRecipient spender = tokenRecipient(_spender);
        if (approve(_spender, _value)) {
            spender.receiveApproval(msg.sender, _value, this, _extraData);
            return true;
        }
    }

    /**
     * Reduce the token balance of the caller.
     *
     * This operation is irreversible.
     *
     * @param _value Number of tokens to burn.
     */
    function burn(uint256 _value) public returns (bool success) {
        // Check whether the account balance exceeds the amount to deduct.
        require(balanceOf[msg.sender] >= _value);   // Check if the sender has enough

        // Deduct the specified amount from the account balance.
        balanceOf[msg.sender] -= _value;

        // Reduce the token supply accordingly.
        totalSupply -= _value;

        Burn(msg.sender, _value);
        return true;
    }

    /**
     * Burn tokens from an account, which may belong to someone else.
     *
     * Burning tokens is irreversible.
     *
     * @param _from Address of the account to debit.
     * @param _value Number of tokens to deduct.
     */
    function burnFrom(address _from, uint256 _value) public returns (bool success) {

        // Check whether the account balance exceeds the amount to deduct.
        require(balanceOf[_from] >= _value);

        // Check whether the other account has a sufficient balance.
        require(_value <= allowance[_from][msg.sender]);

        // Deduct the tokens.
        balanceOf[_from] -= _value;
        allowance[_from][msg.sender] -= _value;

        // Update the total supply.
        totalSupply -= _value;
        Burn(_from, _value);
        return true;
    }
}