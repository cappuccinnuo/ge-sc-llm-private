pragma solidity 0.8.6;
interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } interface IJoin { function asset() external view returns (address); function join(address user, uint128 wad) external returns (uint128); function exit(address user, uint128 wad) external returns (uint128); } interface IFYToken is IERC20 { function underlying() external view returns (address); function join() external view returns (IJoin); function maturity() external view returns (uint256); function mature() external; function mintWithUnderlying(address to, uint256 amount) external; function redeem(address to, uint256 amount) external returns (uint256); function mint(address to, uint256 fyTokenAmount) external; function burn(address from, uint256 fyTokenAmount) external; } interface IOracle { function peek( bytes32 base, bytes32 quote, uint256 amount ) external view returns (uint256 value, uint256 updateTime); function get( bytes32 base, bytes32 quote, uint256 amount ) external returns (uint256 value, uint256 updateTime); } library DataTypes { struct Series { IFYToken fyToken; bytes6 baseId; uint32 maturity; } struct Debt { uint96 max; uint24 min; uint8 dec; uint128 sum; } struct SpotOracle { IOracle oracle; uint32 ratio; } struct Vault { address owner; bytes6 seriesId; bytes6 ilkId; } struct Balances { uint128 art; uint128 ink; } } interface ICauldron { function lendingOracles(bytes6 baseId) external view returns (IOracle); function vaults(bytes12 vault) external view returns (DataTypes.Vault memory); function series(bytes6 seriesId) external view returns (DataTypes.Series memory); function assets(bytes6 assetsId) external view returns (address); function balances(bytes12 vault) external view returns (DataTypes.Balances memory); function debt(bytes6 baseId, bytes6 ilkId) external view returns (DataTypes.Debt memory); function spotOracles(bytes6 baseId, bytes6 ilkId) external returns (DataTypes.SpotOracle memory); function build( address owner, bytes12 vaultId, bytes6 seriesId, bytes6 ilkId ) external returns (DataTypes.Vault memory); function destroy(bytes12 vault) external; function tweak( bytes12 vaultId, bytes6 seriesId, bytes6 ilkId ) external returns (DataTypes.Vault memory); function give(bytes12 vaultId, address receiver) external returns (DataTypes.Vault memory); function stir( bytes12 from, bytes12 to, uint128 ink, uint128 art ) external returns (DataTypes.Balances memory, DataTypes.Balances memory); function pour( bytes12 vaultId, int128 ink, int128 art ) external returns (DataTypes.Balances memory); function roll( bytes12 vaultId, bytes6 seriesId, int128 art ) external returns (DataTypes.Vault memory, DataTypes.Balances memory); function slurp( bytes12 vaultId, uint128 ink, uint128 art ) external returns (DataTypes.Balances memory); function debtFromBase(bytes6 seriesId, uint128 base) external returns (uint128 art); function debtToBase(bytes6 seriesId, uint128 art) external returns (uint128 base); function mature(bytes6 seriesId) external; function accrual(bytes6 seriesId) external returns (uint256); function level(bytes12 vaultId) external returns (int256); } interface IERC2612 { function permit(address owner, address spender, uint256 amount, uint256 deadline, uint8 v, bytes32 r, bytes32 s) external; function nonces(address owner) external view returns (uint256); } interface IPool is IERC20, IERC2612 { function ts() external view returns(int128); function g1() external view returns(int128); function g2() external view returns(int128); function maturity() external view returns(uint32); function scaleFactor() external view returns(uint96); function getCache() external view returns (uint112, uint112, uint32); function base() external view returns(IERC20); function fyToken() external view returns(IFYToken); function getBaseBalance() external view returns(uint112); function getFYTokenBalance() external view returns(uint112); function retrieveBase(address to) external returns(uint128 retrieved); function retrieveFYToken(address to) external returns(uint128 retrieved); function sellBase(address to, uint128 min) external returns(uint128); function buyBase(address to, uint128 baseOut, uint128 max) external returns(uint128); function sellFYToken(address to, uint128 min) external returns(uint128); function buyFYToken(address to, uint128 fyTokenOut, uint128 max) external returns(uint128); function sellBasePreview(uint128 baseIn) external view returns(uint128); function buyBasePreview(uint128 baseOut) external view returns(uint128); function sellFYTokenPreview(uint128 fyTokenIn) external view returns(uint128); function buyFYTokenPreview(uint128 fyTokenOut) external view returns(uint128); function mint(address to, address remainder, uint256 minRatio, uint256 maxRatio) external returns (uint256, uint256, uint256); function mintWithBase(address to, address remainder, uint256 fyTokenToBuy, uint256 minRatio, uint256 maxRatio) external returns (uint256, uint256, uint256); function burn(address baseTo, address fyTokenTo, uint256 minRatio, uint256 maxRatio) external returns (uint256, uint256, uint256); function burnForBase(address to, uint256 minRatio, uint256 maxRatio) external returns (uint256, uint256); function cumulativeBalancesRatio() external view returns (uint256); } interface DaiAbstract { function wards(address) external view returns (uint256); function rely(address) external; function deny(address) external; function name() external view returns (string memory); function symbol() external view returns (string memory); function version() external view returns (string memory); function decimals() external view returns (uint8); function totalSupply() external view returns (uint256); function balanceOf(address) external view returns (uint256); function allowance(address, address) external view returns (uint256); function nonces(address) external view returns (uint256); function DOMAIN_SEPARATOR() external view returns (bytes32); function PERMIT_TYPEHASH() external view returns (bytes32); function transfer(address, uint256) external; function transferFrom(address, address, uint256) external returns (bool); function mint(address, uint256) external; function burn(address, uint256) external; function approve(address, uint256) external returns (bool); function push(address, uint256) external; function pull(address, uint256) external; function move(address, address, uint256) external; function permit(address, address, uint256, uint256, bool, uint8, bytes32, bytes32) external; } contract AccessControl { struct RoleData { mapping (address => bool) members; bytes4 adminRole; } mapping (bytes4 => RoleData) private _roles; bytes4 public constant ROOT = 0x00000000; bytes4 public constant ROOT4146650865 = 0x00000000; bytes4 public constant LOCK = 0xFFFFFFFF; bytes4 public constant LOCK8605463013 = 0xFFFFFFFF; event RoleAdminChanged(bytes4 indexed role, bytes4 indexed newAdminRole); event RoleGranted(bytes4 indexed role, address indexed account, address indexed sender); event RoleRevoked(bytes4 indexed role, address indexed account, address indexed sender); constructor () { _grantRole(ROOT, msg.sender); _setRoleAdmin(LOCK, LOCK); } modifier auth() { require (_hasRole(msg.sig, msg.sender), "Access denied"); _; } modifier admin(bytes4 role) { require (_hasRole(_getRoleAdmin(role), msg.sender), "Only admin"); _; } function hasRole(bytes4 role, address account) external view returns (bool) { return _hasRole(role, account); } function getRoleAdmin(bytes4 role) external view returns (bytes4) { return _getRoleAdmin(role); } function setRoleAdmin(bytes4 role, bytes4 adminRole) external virtual admin(role) { _setRoleAdmin(role, adminRole); } function grantRole(bytes4 role, address account) external virtual admin(role) { _grantRole(role, account); } function grantRoles(bytes4[] memory roles, address account) external virtual { for (uint256 i = 0; i < roles.length; i++) { require (_hasRole(_getRoleAdmin(roles[i]), msg.sender), "Only admin"); _grantRole(roles[i], account); } } function lockRole(bytes4 role) external virtual admin(role) { _setRoleAdmin(role, LOCK); } function revokeRole(bytes4 role, address account) external virtual admin(role) { _revokeRole(role, account); } function revokeRoles(bytes4[] memory roles, address account) external virtual { for (uint256 i = 0; i < roles.length; i++) { require (_hasRole(_getRoleAdmin(roles[i]), msg.sender), "Only admin"); _revokeRole(roles[i], account); } } function renounceRole(bytes4 role, address account) external virtual { require(account == msg.sender, "Renounce only for self"); _revokeRole(role, account); } function _hasRole(bytes4 role, address account) internal view returns (bool) { return _roles[role].members[account]; } function _getRoleAdmin(bytes4 role) internal view returns (bytes4) { return _roles[role].adminRole; } function _setRoleAdmin(bytes4 role, bytes4 adminRole) internal virtual { if (_getRoleAdmin(role) != adminRole) { _roles[role].adminRole = adminRole; emit RoleAdminChanged(role, adminRole); } } function _grantRole(bytes4 role, address account) internal { if (!_hasRole(role, account)) { _roles[role].members[account] = true; emit RoleGranted(role, account, msg.sender); } } function _revokeRole(bytes4 role, address account) internal { if (_hasRole(role, account)) { _roles[role].members[account] = false; emit RoleRevoked(role, account, msg.sender); } } } library RevertMsgExtractor { function getRevertMsg(bytes memory returnData) internal pure returns (string memory) { if (returnData.length < 68) return "Transaction reverted silently"; assembly { returnData := add(returnData, 0x04) } return abi.decode(returnData, (string)); } } library TransferHelper { function safeTransfer( IERC20 token, address to, uint256 value ) internal { (bool success, bytes memory data) = address(token).call(abi.encodeWithSelector(IERC20.transfer.selector, to, value)); if (!(success && _returnTrueOrNothing(data))) revert(RevertMsgExtractor.getRevertMsg(data)); } function safeApprove( IERC20 token, address spender, uint256 value ) internal { (bool success, bytes memory data) = address(token).call(abi.encodeWithSelector(IERC20.approve.selector, spender, value)); if (!(success && _returnTrueOrNothing(data))) revert(RevertMsgExtractor.getRevertMsg(data)); } function safeTransferFrom( IERC20 token, address from, address to, uint256 value ) internal { (bool success, bytes memory data) = address(token).call(abi.encodeWithSelector(IERC20.transferFrom.selector, from, to, value)); if (!(success && _returnTrueOrNothing(data))) revert(RevertMsgExtractor.getRevertMsg(data)); } function safeTransferETH(address payable to, uint256 value) internal { (bool success, bytes memory data) = to.call{value: value}(new bytes(0)); if (!success) revert(RevertMsgExtractor.getRevertMsg(data)); } function _returnTrueOrNothing(bytes memory data) internal pure returns(bool) { return (data.length == 0 || abi.decode(data, (bool))); } } library WMul { function wmul(uint256 x, uint256 y) internal pure returns (uint256 z) { z = x * y; unchecked { z /= 1e18; } } } library CastU256U128 { function u128(uint256 x) internal pure returns (uint128 y) { require (x <= type(uint128).max, "Cast overflow"); y = uint128(x); } } library CastU256I128 { function i128(uint256 x) internal pure returns(int128) { require(x <= uint256(int256(type(int128).max)), "Cast overflow"); return int128(int256(x)); } } library CastU128I128 { function i128(uint128 x) internal pure returns (int128 y) { require (x <= uint128(type(int128).max), "Cast overflow"); y = int128(x); } } interface IWETH9 is IERC20 { event Deposit(address indexed dst, uint wad); event Withdrawal(address indexed src, uint wad); function deposit() external payable; function withdraw(uint wad) external; } library IsContract { function isContract(address account) internal view returns (bool) { return account.code.length > 0; } } contract Router { using IsContract for address; address immutable public owner; constructor () { owner = msg.sender; } function route(address target, bytes calldata data) external payable returns (bytes memory result) { require(msg.sender == owner, "Only owner"); require(target.isContract(), "Target is not a contract"); bool success; (success, result) = target.call(data); if (!success) revert(RevertMsgExtractor.getRevertMsg(result)); } } contract LadleStorage { event JoinAdded(bytes6 indexed assetId, address indexed join); event PoolAdded(bytes6 indexed seriesId, address indexed pool); event ModuleAdded(address indexed module, bool indexed set); event IntegrationAdded(address indexed integration, bool indexed set); event TokenAdded(address indexed token, bool indexed set); event FeeSet(uint256 fee); ICauldron public immutable cauldron; Router public immutable router; IWETH9 public immutable weth; uint256 public borrowingFee; bytes12 cachedVaultId; mapping (bytes6 => IJoin) public joins; mapping (bytes6 => IPool) public pools; mapping (address => bool) public modules; mapping (address => bool) public integrations; mapping (address => bool) public tokens; constructor (ICauldron cauldron_, IWETH9 weth_) { cauldron = cauldron_; router = new Router(); weth = weth_; } }















contract Ladle is LadleStorage, AccessControl() {
    using WMul for uint256;
    using CastU256U128 for uint256;
    using CastU256I128 for uint256;
    using CastU128I128 for uint128;
    using TransferHelper for IERC20;
    using TransferHelper for address payable;
    constructor (ICauldron cauldron, IWETH9 weth) LadleStorage(cauldron, weth) { }
    function getVault(bytes12 vaultId_)
        internal view
        returns (bytes12 vaultId, DataTypes.Vault memory vault)
    {
        if (vaultId_ == bytes12(0)) {  
            require (cachedVaultId != bytes12(0), "Vault not cached");
            vaultId = cachedVaultId;
        } else {
            vaultId = vaultId_;
        }
        vault = cauldron.vaults(vaultId);
        require (vault.owner == msg.sender, "Only vault owner");
    } 
    function getSeries(bytes6 seriesId)
        internal view returns(DataTypes.Series memory series)
    {
        series = cauldron.series(seriesId);
        require (series.fyToken != IFYToken(address(0)), "Series not found");
    }
    function getJoin(bytes6 assetId)
        internal view returns(IJoin join)
    {
        join = joins[assetId];
        require (join != IJoin(address(0)), "Join not found");
    }
    function getPool(bytes6 seriesId)
        internal view returns(IPool pool)
    {
        pool = pools[seriesId];
        require (pool != IPool(address(0)), "Pool not found");
    }
    function addIntegration(address integration, bool set)
        external
        auth
    {
        _addIntegration(integration, set);
    }
    function _addIntegration(address integration, bool set)
        private
    {
        integrations[integration] = set;
        emit IntegrationAdded(integration, set);
    }
    function addToken(address token, bool set)
        external
        auth
    {
        _addToken(token, set);
    }
    function _addToken(address token, bool set)
        private
    {
        tokens[token] = set;
        emit TokenAdded(token, set);
    }
    function addJoin(bytes6 assetId, IJoin join)
        external
        auth
    {
        address asset = cauldron.assets(assetId);
        require (asset != address(0), "Asset not found");
        require (join.asset() == asset, "Mismatched asset and join");
        joins[assetId] = join;
        bool set = (join != IJoin(address(0))) ? true : false;
        _addToken(asset, set);                   
        emit JoinAdded(assetId, address(join));
    }
    function addPool(bytes6 seriesId, IPool pool)
        external
        auth
    {
        IFYToken fyToken = getSeries(seriesId).fyToken;
        require (fyToken == pool.fyToken(), "Mismatched pool fyToken and series");
        require (fyToken.underlying() == address(pool.base()), "Mismatched pool base and series");
        pools[seriesId] = pool;
        bool set = (pool != IPool(address(0))) ? true : false;
        _addToken(address(fyToken), set);        
        _addToken(address(pool), set);           
        _addIntegration(address(pool), set);     
        emit PoolAdded(seriesId, address(pool));
    }
    function addModule(address module, bool set)
        external
        auth
    {
        modules[module] = set;
        emit ModuleAdded(module, set);
    }
    function setFee(uint256 fee)
        external
        auth
    {
        borrowingFee = fee;
        emit FeeSet(fee);
    }
    function batch(bytes[] calldata calls) external payable returns(bytes[] memory results) {
        results = new bytes[](calls.length);
        for (uint256 i; i < calls.length; i++) {
            (bool success, bytes memory result) = address(this).delegatecall(calls[i]);
            if (!success) revert(RevertMsgExtractor.getRevertMsg(result));
            results[i] = result;
        }
        cachedVaultId = bytes12(0);
    }
    function route(address integration, bytes calldata data)
        external payable
        returns (bytes memory result)
    {
        require(integrations[integration], "Unknown integration");
        return router.route(integration, data);
    }
    function moduleCall(address module, bytes calldata data)
        external payable
        returns (bytes memory result)
    {
        require (modules[module], "Unregistered module");
        bool success;
        (success, result) = module.delegatecall(data);
        if (!success) revert(RevertMsgExtractor.getRevertMsg(result));
    }
    function forwardPermit(IERC2612 token, address spender, uint256 amount, uint256 deadline, uint8 v, bytes32 r, bytes32 s)
        external payable
    {
        require(tokens[address(token)], "Unknown token");
        token.permit(msg.sender, spender, amount, deadline, v, r, s);
    }
    function forwardDaiPermit(DaiAbstract token, address spender, uint256 nonce, uint256 deadline, bool allowed, uint8 v, bytes32 r, bytes32 s)
        external payable
    {
        require(tokens[address(token)], "Unknown token");
        token.permit(msg.sender, spender, nonce, deadline, allowed, v, r, s);
    }
    function transfer(IERC20 token, address receiver, uint128 wad)
        external payable
    {
        require(tokens[address(token)], "Unknown token");
        token.safeTransferFrom(msg.sender, receiver, wad);
    }
    function retrieve(IERC20 token, address to) 
        external payable
        returns (uint256 amount)
    {
        require(tokens[address(token)], "Unknown token");
        amount = token.balanceOf(address(this));
        token.safeTransfer(to, amount);
    }
    receive() external payable { 
        require (msg.sender == address(weth), "Only receive from WETH");
    }
    function joinEther(bytes6 etherId)
        external payable
        returns (uint256 ethTransferred)
    {
        ethTransferred = address(this).balance;
        IJoin wethJoin = getJoin(etherId);
        weth.deposit{ value: ethTransferred }();
        IERC20(address(weth)).safeTransfer(address(wethJoin), ethTransferred);
    }
    function exitEther(address payable to)
        external payable
        returns (uint256 ethTransferred)
    {
        ethTransferred = weth.balanceOf(address(this));
        weth.withdraw(ethTransferred);
        to.safeTransferETH(ethTransferred);
    }
    function _generateVaultId(uint8 salt) private view returns (bytes12) {
        return bytes12(keccak256(abi.encodePacked(msg.sender, block.timestamp, salt)));
    }
    function build(bytes6 seriesId, bytes6 ilkId, uint8 salt)
        external payable
        returns(bytes12, DataTypes.Vault memory)
    {
        return _build(seriesId, ilkId, salt);
    }
    function _build(bytes6 seriesId, bytes6 ilkId, uint8 salt)
        private
        returns(bytes12 vaultId, DataTypes.Vault memory vault)
    {
        vaultId = _generateVaultId(salt);
        while (cauldron.vaults(vaultId).seriesId != bytes6(0)) vaultId = _generateVaultId(++salt);  
        vault = cauldron.build(msg.sender, vaultId, seriesId, ilkId);
        cachedVaultId = vaultId;
    }
    function tweak(bytes12 vaultId_, bytes6 seriesId, bytes6 ilkId)
        external payable
        returns(DataTypes.Vault memory vault)
    {
        (bytes12 vaultId, ) = getVault(vaultId_);  
        vault = cauldron.tweak(vaultId, seriesId, ilkId);
    }
    function give(bytes12 vaultId_, address receiver)
        external payable
        returns(DataTypes.Vault memory vault)
    {
        (bytes12 vaultId, ) = getVault(vaultId_);
        vault = cauldron.give(vaultId, receiver);
    }
    function destroy(bytes12 vaultId_)
        external payable
    {
        (bytes12 vaultId, ) = getVault(vaultId_);
        cauldron.destroy(vaultId);
    }
    function stir(bytes12 from, bytes12 to, uint128 ink, uint128 art)
        external payable
    {
        if (ink > 0) require (cauldron.vaults(from).owner == msg.sender, "Only origin vault owner");
        if (art > 0) require (cauldron.vaults(to).owner == msg.sender, "Only destination vault owner");
        cauldron.stir(from, to, ink, art);
    }
    function _pour(bytes12 vaultId, DataTypes.Vault memory vault, address to, int128 ink, int128 art)
        private
    {
        DataTypes.Series memory series;
        if (art != 0) series = getSeries(vault.seriesId);
        int128 fee;
        if (art > 0 && vault.ilkId != series.baseId && borrowingFee != 0)
            fee = ((series.maturity - block.timestamp) * uint256(int256(art)).wmul(borrowingFee)).i128();
        cauldron.pour(vaultId, ink, art + fee);
        if (ink != 0) {
            IJoin ilkJoin = getJoin(vault.ilkId);
            if (ink > 0) ilkJoin.join(vault.owner, uint128(ink));
            if (ink < 0) ilkJoin.exit(to, uint128(-ink));
        }
        if (art != 0) {
            if (art > 0) series.fyToken.mint(to, uint128(art));
            else series.fyToken.burn(msg.sender, uint128(-art));
        }
    }
    function pour(bytes12 vaultId_, address to, int128 ink, int128 art)
        external payable
    {
        (bytes12 vaultId, DataTypes.Vault memory vault) = getVault(vaultId_);
        _pour(vaultId, vault, to, ink, art);
    }
    function serve(bytes12 vaultId_, address to, uint128 ink, uint128 base, uint128 max)
        external payable
        returns (uint128 art)
    {
        (bytes12 vaultId, DataTypes.Vault memory vault) = getVault(vaultId_);
        IPool pool = getPool(vault.seriesId);
        art = pool.buyBasePreview(base);
        _pour(vaultId, vault, address(pool), ink.i128(), art.i128());
        pool.buyBase(to, base, max);
    }
    function close(bytes12 vaultId_, address to, int128 ink, int128 art)
        external payable
        returns (uint128 base)
    {
        require (art < 0, "Only repay debt");                                           
        (bytes12 vaultId, DataTypes.Vault memory vault) = getVault(vaultId_);
        DataTypes.Series memory series = getSeries(vault.seriesId);
        base = cauldron.debtToBase(vault.seriesId, uint128(-art));
        cauldron.pour(vaultId, ink, art);
        if (ink != 0) {
            IJoin ilkJoin = getJoin(vault.ilkId);
            if (ink > 0) ilkJoin.join(vault.owner, uint128(ink));
            if (ink < 0) ilkJoin.exit(to, uint128(-ink));
        }
        IJoin baseJoin = getJoin(series.baseId);
        baseJoin.join(msg.sender, base);
    }
    function repay(bytes12 vaultId_, address to, int128 ink, uint128 min)
        external payable
        returns (uint128 art)
    {
        (bytes12 vaultId, DataTypes.Vault memory vault) = getVault(vaultId_);
        DataTypes.Series memory series = getSeries(vault.seriesId);
        IPool pool = getPool(vault.seriesId);
        art = pool.sellBase(address(series.fyToken), min);
        _pour(vaultId, vault, to, ink, -(art.i128()));
    }
    function repayVault(bytes12 vaultId_, address to, int128 ink, uint128 max)
        external payable
        returns (uint128 base)
    {
        (bytes12 vaultId, DataTypes.Vault memory vault) = getVault(vaultId_);
        DataTypes.Series memory series = getSeries(vault.seriesId);
        IPool pool = getPool(vault.seriesId);
        DataTypes.Balances memory balances = cauldron.balances(vaultId);
        base = pool.buyFYToken(address(series.fyToken), balances.art, max);
        _pour(vaultId, vault, to, ink, -(balances.art.i128()));
        pool.retrieveBase(msg.sender);
    }
    function roll(bytes12 vaultId_, bytes6 newSeriesId, uint8 loan, uint128 max)
        external payable
        returns (DataTypes.Vault memory vault, uint128 newDebt)
    {
        bytes12 vaultId;
        (vaultId, vault) = getVault(vaultId_);
        DataTypes.Balances memory balances = cauldron.balances(vaultId);
        DataTypes.Series memory series = getSeries(vault.seriesId);
        DataTypes.Series memory newSeries = getSeries(newSeriesId);
        {
            IPool pool = getPool(newSeriesId);
            IFYToken fyToken = IFYToken(newSeries.fyToken);
            IJoin baseJoin = getJoin(series.baseId);
            uint128 base = cauldron.debtToBase(vault.seriesId, balances.art);
            fyToken.mint(address(pool), base * loan);                 
            newDebt = pool.buyBase(address(baseJoin), base, max);
            baseJoin.join(address(baseJoin), base);                   
            pool.retrieveFYToken(address(fyToken));                  
            fyToken.burn(address(fyToken), (base * loan) - newDebt);     
        }
        if (vault.ilkId != newSeries.baseId && borrowingFee != 0)
            newDebt += ((newSeries.maturity - block.timestamp) * uint256(newDebt).wmul(borrowingFee)).u128();   
        (vault,) = cauldron.roll(vaultId, newSeriesId, newDebt.i128() - balances.art.i128());  
        return (vault, newDebt);
    }
    function repayFromLadle(bytes12 vaultId_, address to)
        external payable
        returns (uint256 repaid)
    {
        (bytes12 vaultId, DataTypes.Vault memory vault) = getVault(vaultId_);
        DataTypes.Series memory series = getSeries(vault.seriesId);
        DataTypes.Balances memory balances = cauldron.balances(vaultId);
        uint256 amount = series.fyToken.balanceOf(address(this));
        if (amount == 0 || balances.art == 0) return 0;
        repaid = amount <= balances.art ? amount : balances.art;
        cauldron.pour(vaultId, 0, -(repaid.i128()));
        series.fyToken.burn(address(this), repaid);
        if (repaid < amount) IERC20(address(series.fyToken)).safeTransfer(to, repaid - amount);
    }
    function closeFromLadle(bytes12 vaultId_, address to)
        external payable
        returns (uint256 repaid)
    {
        (bytes12 vaultId, DataTypes.Vault memory vault) = getVault(vaultId_);
        DataTypes.Series memory series = getSeries(vault.seriesId);
        DataTypes.Balances memory balances = cauldron.balances(vaultId);
        IERC20 base = IERC20(cauldron.assets(series.baseId));
        uint256 amount = base.balanceOf(address(this));
        if (amount == 0 || balances.art == 0) return 0;
        uint256 debtInBase = cauldron.debtToBase(vault.seriesId, balances.art);
        uint128 repaidInBase = ((amount <= debtInBase) ? amount : debtInBase).u128();
        repaid = (repaidInBase == debtInBase) ? balances.art : cauldron.debtFromBase(vault.seriesId, repaidInBase);
        cauldron.pour(vaultId, 0, -(repaid.i128()));
        IJoin baseJoin = getJoin(series.baseId);
        base.safeTransfer(address(baseJoin), repaidInBase);
        baseJoin.join(address(this), repaidInBase);
        if (repaidInBase < amount) base.safeTransfer(to, repaidInBase - amount);
    }
    function redeem(bytes6 seriesId, address to, uint256 wad)
        external payable
        returns (uint256)
    {
        IFYToken fyToken = getSeries(seriesId).fyToken;
        return fyToken.redeem(to, wad != 0 ? wad : fyToken.balanceOf(address(this)));
    }
}