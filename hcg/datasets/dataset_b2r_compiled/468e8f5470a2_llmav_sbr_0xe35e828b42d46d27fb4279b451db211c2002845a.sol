pragma solidity 0.4.21;


contract DSAuthority {
    function canCall(
        address src, address dst, bytes4 sig
    ) public view returns (bool);
}

contract DSAuthEvents {
    event LogSetAuthority (address indexed authority);
    event LogSetOwner     (address indexed owner);
}

contract DSAuth is DSAuthEvents {
    DSAuthority  public  authority;
    address      public  owner;

    function DSAuth() public {
        owner = msg.sender;
        emit LogSetOwner(msg.sender);
    }

    function setOwner(address owner_)
        public
        auth
    {
        owner = owner_;
        emit LogSetOwner(owner);
    }

    function setAuthority(DSAuthority authority_)
        public
        auth
    {
        authority = authority_;
        emit LogSetAuthority(authority);
    }

    modifier auth {
        require(isAuthorized(msg.sender, msg.sig));
        _;
    }

    function isAuthorized(address src, bytes4 sig) internal view returns (bool) {
        if (src == address(this)) {
            return true;
        } else if (src == owner) {
            return true;
        } else if (authority == DSAuthority(0)) {
            return false;
        } else {
            return authority.canCall(src, this, sig);
        }
    }
}


contract DSNote {
    event LogNote(
        bytes4   indexed  sig,
        address  indexed  guy,
        bytes32  indexed  foo,
        bytes32  indexed  bar,
        uint              wad,
        bytes             fax
    ) anonymous;

    modifier note {
        bytes32 foo;
        bytes32 bar;

        assembly {
            foo := calldataload(4)
            bar := calldataload(36)
        }

        emit LogNote(msg.sig, msg.sender, foo, bar, msg.value, msg.data);

        _;
    }
}


contract DSStop is DSNote, DSAuth {

    bool public stopped;

    modifier stoppable {
        require(!stopped);
        _;
    }
    function stop() public auth note {
        stopped = true;
    }
    function start() public auth note {
        stopped = false;
    }

}


contract ERC20Events {
    event Approval(address indexed src, address indexed guy, uint wad);
    event Transfer(address indexed src, address indexed dst, uint wad);
}

contract ERC20 is ERC20Events {
    function totalSupply() public view returns (uint);
    function balanceOf(address guy) public view returns (uint);
    function allowance(address src, address guy) public view returns (uint);

    function approve(address guy, uint wad) public returns (bool);
    function transfer(address dst, uint wad) public returns (bool);
    function transferFrom(
        address src, address dst, uint wad
    ) public returns (bool);
}


contract DSMath {
    function add(uint x, uint y) internal pure returns (uint z) {
        require((z = x + y) >= x);
    }
    function sub(uint x, uint y) internal pure returns (uint z) {
        require((z = x - y) <= x);
    }
    function mul(uint x, uint y) internal pure returns (uint z) {
        require(y == 0 || (z = x * y) / y == x);
    }

    function min(uint x, uint y) internal pure returns (uint z) {
        return x <= y ? x : y;
    }
    function max(uint x, uint y) internal pure returns (uint z) {
        return x >= y ? x : y;
    }
    function imin(int x, int y) internal pure returns (int z) {
        return x <= y ? x : y;
    }
    function imax(int x, int y) internal pure returns (int z) {
        return x >= y ? x : y;
    }

    uint constant WAD = 10 ** 18;
    uint constant RAY = 10 ** 27;

    function wmul(uint x, uint y) internal pure returns (uint z) {
        z = add(mul(x, y), WAD / 2) / WAD;
    }
    function rmul(uint x, uint y) internal pure returns (uint z) {
        z = add(mul(x, y), RAY / 2) / RAY;
    }
    function wdiv(uint x, uint y) internal pure returns (uint z) {
        z = add(mul(x, WAD), y / 2) / y;
    }
    function rdiv(uint x, uint y) internal pure returns (uint z) {
        z = add(mul(x, RAY), y / 2) / y;
    }

    // This famous algorithm is called "exponentiation by squaring"
    // and calculates x^n with x as fixed-point and n as regular unsigned.
    //
    // It's O(log n), instead of O(n) for naive repeated multiplication.
    //
    // These facts are why it works:
    //
    //  If n is even, then x^n = (x^2)^(n/2).
    //  If n is odd,  then x^n = x * x^(n-1),
    //   and applying the equation for even x gives
    //    x^n = x * (x^2)^((n-1) / 2).
    //
    //  Also, EVM division is flooring and
    //    floor[(n-1) / 2] = floor[n / 2].
    //
    function rpow(uint x, uint n) internal pure returns (uint z) {
        z = n % 2 != 0 ? x : RAY;

        for (n /= 2; n != 0; n /= 2) {
            x = rmul(x, x);

            if (n % 2 != 0) {
                z = rmul(z, x);
            }
        }
    }
}


contract DSTokenBase is ERC20, DSMath {
    uint256                                            _supply;
    mapping (address => uint256)                       _balances;
    mapping (address => mapping (address => uint256))  _approvals;

    function DSTokenBase(uint supply) public {
        _balances[msg.sender] = supply;
        _supply = supply;
    }

    function totalSupply() public view returns (uint) {
        return _supply;
    }
    function balanceOf(address src) public view returns (uint) {
        return _balances[src];
    }
    function allowance(address src, address guy) public view returns (uint) {
        return _approvals[src][guy];
    }

    function transfer(address dst, uint wad) public returns (bool) {
        return transferFrom(msg.sender, dst, wad);
    }

    function transferFrom(address src, address dst, uint wad)
        public
        returns (bool)
    {
        if (src != msg.sender) {
            _approvals[src][msg.sender] = sub(_approvals[src][msg.sender], wad);
        }

        _balances[src] = sub(_balances[src], wad);
        _balances[dst] = add(_balances[dst], wad);

        emit Transfer(src, dst, wad);

        return true;
    }

    function approve(address guy, uint wad) public returns (bool) {
        _approvals[msg.sender][guy] = wad;

        emit Approval(msg.sender, guy, wad);

        return true;
    }
}


contract DSToken is DSTokenBase(0), DSStop {

    string  public  symbol = "";
    string   public  name = "";
    uint256  public  decimals = 18; // standard token precision. override to customize

    function DSToken(
        string symbol_,
        string name_
    ) public {
        symbol = symbol_;
        name = name_;
    }

    event Mint(address indexed guy, uint wad);
    event Burn(address indexed guy, uint wad);

    function setName(string name_) public auth {
        name = name_;
    }

    function approve(address guy) public stoppable returns (bool) {
        return super.approve(guy, uint(-1));
    }

    function approve(address guy, uint wad) public stoppable returns (bool) {
        return super.approve(guy, wad);
    }

    function transferFrom(address src, address dst, uint wad)
        public
        stoppable
        returns (bool)
    {
        if (src != msg.sender && _approvals[src][msg.sender] != uint(-1)) {
            _approvals[src][msg.sender] = sub(_approvals[src][msg.sender], wad);
        }

        _balances[src] = sub(_balances[src], wad);
        _balances[dst] = add(_balances[dst], wad);

        emit Transfer(src, dst, wad);

        return true;
    }

    function push(address dst, uint wad) public {
        transferFrom(msg.sender, dst, wad);
    }
    function pull(address src, uint wad) public {
        transferFrom(src, msg.sender, wad);
    }
    function move(address src, address dst, uint wad) public {
        transferFrom(src, dst, wad);
    }

    function mint(uint wad) public {
        mint(msg.sender, wad);
    }
    function burn(uint wad) public {
        burn(msg.sender, wad);
    }
    function mint(address guy, uint wad) public auth stoppable {
        _balances[guy] = add(_balances[guy], wad);
        _supply = add(_supply, wad);
        emit Mint(guy, wad);
    }
    function burn(address guy, uint wad) public auth stoppable {
        if (guy != msg.sender && _approvals[guy][msg.sender] != uint(-1)) {
            _approvals[guy][msg.sender] = sub(_approvals[guy][msg.sender], wad);
        }

        _balances[guy] = sub(_balances[guy], wad);
        _supply = sub(_supply, wad);
        emit Burn(guy, wad);
    }
}


//==============================
// Usage instructions
// 1. Deploy the DSToken contract.
//
// 2. Deploy TICDist, the token management contract.
//
// 3. In the wallet, link DSToken to the management contract.
//
// 4. Configure the parameters.
//
// Founder parameters for setDistConfig
//["0xc94cd681477e6a70a4797a9Cbaa9F1E52366823c","0xCc1696E57E2Cd0dCd61164eE884B4994EA3B916A","0x9bD5DB3059186FA8eeAD8e4275a2DA50F0380528"] // Three founders
//[51,15,34] // Respective allocations of 51%, 15% and 34%.
// Lockup parameters for setLockedConfig
//["0xc94cd681477e6a70a4797a9Cbaa9F1E52366823c"] // Only the first founder's tokens are subject to a lockup.
//[50]	// Lock 50% of the first founder's own allocation.
//[10]	// The lockup ends 10 days after distribution begins.
//
// 5. Call startDist to begin distribution.
//==============================

//===============================
// TIC token management contract
//===============================
contract TICDist is DSAuth, DSMath {

    DSToken  public  TIC;                   // TIC token instance
    uint256  public  initSupply = 0;        // Initial token supply for distribution
    uint256  public  decimals = 18;         // Token precision defaults to 18 decimal places. Changing this value is discouraged.

    // Distribution parameters
    uint public distDay = 0;                // Distribution start date
    bool public isDistConfig = false;       // Whether distribution has been configured
    bool public isLockedConfig = false;     // Whether lockups have been configured
    
    bool public bTest = true;               // For demonstration purposes, release 1% per day when tokens are locked.
    
    struct Detail {  
        uint distPercent;   // Percentage allocated to the founder at distribution
        uint lockedPercent; // Percentage of the founder's allocation locked at distribution
        uint lockedDay;     // Lockup period for the founder at distribution
        uint256 lockedToken;   // Tokens locked for the founder at distribution
    }

    address[] public founderList;                 // List of founders
    mapping (address => Detail)  public  founders;// Percentage allocated to the founder at distribution
    
    // Default constructor
    function TICDist(uint256 initial_supply) public {
        initSupply = initial_supply;
    }

    // Link the management contract to the token interface. On creation, all tokens are initially in the issuer's account.
    // @param  {DSToken} tic Token instance.
    function setTIC(DSToken  tic) public auth {
        // Check that no token has previously been linked.
        assert(address(TIC) == address(0));
        // The management contract must own the token contract.
        assert(tic.owner() == address(this));
        // The total supply must be nonzero.
        assert(tic.totalSupply() == 0);
        // Assign the values.
        TIC = tic;
        // Initialize the total supply and deposit all tokens in the contract's account.
        initSupply = initSupply*10**uint256(decimals);
        TIC.mint(initSupply);
    }

    // Configure distribution.
    // @param  {address[]nt} founders_ List of founders.
    // @param  {uint[]} percents_ Founders' allocation percentages, which must sum to less than 100.
    function setDistConfig(address[] founders_, uint[] percents_) public auth {
        // Check whether configuration has already taken place.
        assert(isDistConfig == false);
        // Validate the input parameters.
        assert(founders_.length > 0);
        assert(founders_.length == percents_.length);
        uint all_percents = 0;
        uint i = 0;
        for (i=0; i<percents_.length; ++i){
            assert(percents_[i] > 0);
            assert(founders_[i] != address(0));
            all_percents += percents_[i];
        }
        assert(all_percents <= 100);
        // Assign the values.
        founderList = founders_;
        for (i=0; i<founders_.length; ++i){
            founders[founders_[i]].distPercent = percents_[i];
        }
        // Set the configuration flag.
        isDistConfig = true;
    }

    // Configure token lockups for distribution.
    // @param  {address[]} founders_ Include only founders whose tokens are subject to a lockup.
    // @param  {uint[]} percents_ Corresponding lockup percentages.
    // @param  {uint[]} days_ Corresponding lockup periods in days after distribution, measured from distDay.
    function setLockedConfig(address[] founders_, uint[] percents_, uint[] days_) public auth {
        // Distribution must be configured first.
        assert(isDistConfig == true);
        // Check whether configuration has already taken place.
        assert(isLockedConfig == false);
        // Check whether any values were supplied.
        if (founders_.length > 0){
            // Validate the input parameters.
            assert(founders_.length == percents_.length);
            assert(founders_.length == days_.length);
            uint i = 0;
            for (i=0; i<percents_.length; ++i){
                assert(percents_[i] > 0);
                assert(percents_[i] <= 100);
                assert(days_[i] > 0);
                assert(founders_[i] != address(0));
            }
            // Assign the values.
            for (i=0; i<founders_.length; ++i){
                founders[founders_[i]].lockedPercent = percents_[i];
                founders[founders_[i]].lockedDay = days_[i];
            }
        }
        // Set the configuration flag.
        isLockedConfig = true;
    }

    // Begin distribution.
    function startDist() public auth {
        // Distribution must not have taken place previously.
        assert(distDay == 0);
        // Check that configuration is complete.
        assert(isDistConfig == true);
        assert(isLockedConfig == true);
        // Initialize token allocations for each founder.
        uint i = 0;
        for(i=0; i<founderList.length; ++i){
            // Calculate the founder's allocation.
            uint256 all_token_num = TIC.totalSupply()*founders[founderList[i]].distPercent/100;
            assert(all_token_num > 0);
            // Calculate the amount subject to the lockup.
            uint256 locked_token_num = all_token_num*founders[founderList[i]].lockedPercent/100;
            // Record the number of locked tokens.
            founders[founderList[i]].lockedToken = locked_token_num;
            // Distribute tokens to the founder.
            TIC.push(founderList[i], all_token_num - locked_token_num);
        }
        // Set the distribution date.
        distDay = today();
        // Update the lockup dates.
        for(i=0; i<founderList.length; ++i){
            if (founders[founderList[i]].lockedDay != 0){
                founders[founderList[i]].lockedDay += distDay;
            }
        }
    }

    // Check whether the lockup period has elapsed and release the tokens.
    function checkLockedToken() public {
        // Distribution must already have taken place.
        assert(distDay != 0);
        // The founder must be subject to a lockup.
        assert(founders[msg.sender].lockedDay > 0);
        // There must be tokens still locked.
        assert(founders[msg.sender].lockedToken > 0);
        if (bTest){
            // Calculate the share to unlock.
            uint unlock_percent = today() - distDay;
            if(unlock_percent > founders[msg.sender].lockedPercent){
                unlock_percent = founders[msg.sender].lockedPercent;
            }
            // Determine the total token allocation.
            uint256 all_token_num = TIC.totalSupply()*founders[msg.sender].distPercent/100;
            // Calculate the amount subject to the lockup.
            uint256 locked_token_num = all_token_num*founders[msg.sender].lockedPercent/100;
            // Amount to release each day
            uint256 unlock_token_num = locked_token_num*unlock_percent/founders[msg.sender].lockedPercent;
            if (unlock_token_num > founders[msg.sender].lockedToken){
                unlock_token_num = founders[msg.sender].lockedToken;
            }
            // Release the tokens.
            TIC.push(msg.sender, unlock_token_num);
            // Reduce the recorded number of locked tokens.
            founders[msg.sender].lockedToken -= unlock_token_num;
        } else {
            // Check whether the release date has passed.
            assert(today() > founders[msg.sender].lockedDay);
            // Release the tokens.
            TIC.push(msg.sender, founders[msg.sender].lockedToken);
            // Clear the recorded number of locked tokens.
            founders[msg.sender].lockedToken = 0;
        }
    }

    // Get the current time in days.
    function today() public constant returns (uint) {
        return time() / 24 hours;
        // TODO test
        //return time() / 1 minutes;
    }
   
    // Get the blockchain timestamp in seconds.
    function time() public constant returns (uint) {
        return block.timestamp;
    }
}