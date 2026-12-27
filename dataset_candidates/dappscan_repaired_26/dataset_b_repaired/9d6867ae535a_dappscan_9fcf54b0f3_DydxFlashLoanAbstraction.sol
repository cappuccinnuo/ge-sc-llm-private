pragma solidity 0.6.9;
pragma experimental ABIEncoderV2;
library SafeMath { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b > a) return (false, 0); return (true, a - b); } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a / b); } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a % b); } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) return 0; uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: modulo by zero"); return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); return a - b; } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a / b; } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a % b; } } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library Address { function isContract(address account) internal view returns (bool) { uint256 size; assembly { size := extcodesize(account) } return size > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{ value: amount }(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCall(target, data, "Address: low-level call failed"); } function functionCall(address target, bytes memory data, string memory errorMessage) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue(address target, bytes memory data, uint256 value) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue(address target, bytes memory data, uint256 value, string memory errorMessage) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); require(isContract(target), "Address: call to non-contract"); (bool success, bytes memory returndata) = target.call{ value: value }(data); return _verifyCallResult(success, returndata, errorMessage); } function functionStaticCall(address target, bytes memory data) internal view returns (bytes memory) { return functionStaticCall(target, data, "Address: low-level static call failed"); } function functionStaticCall(address target, bytes memory data, string memory errorMessage) internal view returns (bytes memory) { require(isContract(target), "Address: static call to non-contract"); (bool success, bytes memory returndata) = target.staticcall(data); return _verifyCallResult(success, returndata, errorMessage); } function functionDelegateCall(address target, bytes memory data) internal returns (bytes memory) { return functionDelegateCall(target, data, "Address: low-level delegate call failed"); } function functionDelegateCall(address target, bytes memory data, string memory errorMessage) internal returns (bytes memory) { require(isContract(target), "Address: delegate call to non-contract"); (bool success, bytes memory returndata) = target.delegatecall(data); return _verifyCallResult(success, returndata, errorMessage); } function _verifyCallResult(bool success, bytes memory returndata, string memory errorMessage) private pure returns(bytes memory) { if (success) { return returndata; } else { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } } library SafeERC20 { using SafeMath for uint256; using Address for address; function safeTransfer(IERC20 token, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transfer.selector, to, value)); } function safeTransferFrom(IERC20 token, address from, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transferFrom.selector, from, to, value)); } function safeApprove(IERC20 token, address spender, uint256 value) internal { require((value == 0) || (token.allowance(address(this), spender) == 0), "SafeERC20: approve from non-zero to non-zero allowance" ); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, value)); } function safeIncreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).add(value); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function safeDecreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).sub(value, "SafeERC20: decreased allowance below zero"); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function _callOptionalReturn(IERC20 token, bytes memory data) private { bytes memory returndata = address(token).functionCall(data, "SafeERC20: low-level call failed"); if (returndata.length > 0) { require(abi.decode(returndata, (bool)), "SafeERC20: ERC20 operation did not succeed"); } } } library Transfers { using SafeERC20 for IERC20; function _getBalance(address _token) internal view returns (uint256 _balance) { return IERC20(_token).balanceOf(address(this)); } function _approveFunds(address _token, address _to, uint256 _amount) internal { uint256 _allowance = IERC20(_token).allowance(address(this), _to); if (_allowance > _amount) { IERC20(_token).safeDecreaseAllowance(_to, _allowance - _amount); } else if (_allowance < _amount) { IERC20(_token).safeIncreaseAllowance(_to, _amount - _allowance); } } function _pullFunds(address _token, address _from, uint256 _amount) internal { if (_amount == 0) return; IERC20(_token).safeTransferFrom(_from, address(this), _amount); } function _pushFunds(address _token, address _to, uint256 _amount) internal { if (_amount == 0) return; IERC20(_token).safeTransfer(_to, _amount); } }   interface SoloMargin { function getMarketTokenAddress(uint256 _marketId) external view returns (address _token); function getNumMarkets() external view returns (uint256 _numMarkets); function operate(Account.Info[] memory _accounts, Actions.ActionArgs[] memory _actions) external; } interface ICallee { function callFunction(address _sender, Account.Info memory _accountInfo, bytes memory _data) external; } library Account { struct Info { address owner; uint256 number; } } library Actions { enum ActionType { Deposit, Withdraw, Transfer, Buy, Sell, Trade, Liquidate, Vaporize, Call } struct ActionArgs { ActionType actionType; uint256 accountId; Types.AssetAmount amount; uint256 primaryMarketId; uint256 secondaryMarketId; address otherAddress; uint256 otherAccountId; bytes data; } } library Types { enum AssetDenomination { Wei, Par } enum AssetReference { Delta, Target } struct AssetAmount { bool sign; AssetDenomination denomination; AssetReference ref; uint256 value; } } library $ { enum Network { Mainnet, Ropsten, Rinkeby, Kovan, Goerli } Network constant NETWORK = Network.Mainnet; bool constant DEBUG = NETWORK != Network.Mainnet; function debug(string memory _message) internal { address _from = msg.sender; if (DEBUG) emit Debug(_from, _message); } function debug(string memory _message, uint256 _value) internal { address _from = msg.sender; if (DEBUG) emit Debug(_from, _message, _value); } function debug(string memory _message, address _address) internal { address _from = msg.sender; if (DEBUG) emit Debug(_from, _message, _address); } event Debug(address indexed _from, string _message); event Debug(address indexed _from, string _message, uint256 _value); event Debug(address indexed _from, string _message, address _address); address constant GRO = 0x09e64c2B61a5f1690Ee6fbeD9baf5D6990F8dFd0; address constant DAI = 0x6B175474E89094C44Da98b954EedeAC495271d0F; address constant USDC = 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48; address constant USDT = 0xdAC17F958D2ee523a2206206994597C13D831ec7; address constant SUSD = 0x57Ab1ec28D129707052df4dF418D58a2D46d5f51; address constant TUSD = 0x0000000000085d4780B73119b644AE5ecd22b376; address constant BUSD = 0x4Fabb145d64652a948d72533023f6E7A623C7C53; address constant WBTC = 0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599; address constant WETH = 0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2; address constant BAT = 0x0D8775F648430679A709E98d2b0Cb6250d2887EF; address constant ENJ = 0xF629cBd94d3791C9250152BD8dfBDF380E2a3B9c; address constant KNC = 0xdd974D5C2e2928deA5F71b9825b8b646686BD200; address constant AAVE = 0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9; address constant LEND = 0x80fB784B7eD66730e8b1DBd9820aFD29931aab03; address constant LINK = 0x514910771AF9Ca656af840dff83E8264EcF986CA; address constant MANA = 0x0F5D2fB29fb7d3CFeE444a200298f468908cC942; address constant MKR = 0x9f8F72aA9304c8B593d555F12eF6589cC3A579A2; address constant REN = 0x408e41876cCCDC0F92210600ef50372656052a38; address constant REP = 0x1985365e9f78359a9B6AD760e32412f4a445E862; address constant SNX = 0xC011a73ee8576Fb46F5E1c5751cA3B9Fe0af2a6F; address constant ZRX = 0xE41d2489571d322189246DaFA5ebDe1F4699F498; address constant UNI = 0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984; address constant YFI = 0x0bc529c00C6401aEF6D220BE8C6Ea1667F6Ad93e; address constant aETH = 0x3a3A65aAb0dd2A17E3F1947bA16138cd37d08c04; address constant aDAI = 0xfC1E690f61EFd961294b3e1Ce3313fBD8aa4f85d; address constant aUSDC = 0x9bA00D6856a4eDF4665BcA2C2309936572473B7E; address constant aSUSD = 0x625aE63000f46200499120B906716420bd059240; address constant aTUSD = 0x4DA9b813057D04BAef4e5800E36083717b4a0341; address constant aUSDT = 0x71fc860F7D3A592A4a98740e39dB31d25db65ae8; address constant aBUSD = 0x6Ee0f7BB50a54AB5253dA0667B0Dc2ee526C30a8; address constant aBAT = 0xE1BA0FB44CCb0D11b80F92f4f8Ed94CA3fF51D00; address constant aENJ = 0x712DB54daA836B53Ef1EcBb9c6ba3b9Efb073F40; address constant aKNC = 0x9D91BE44C06d373a8a226E1f3b146956083803eB; address constant aAAVE = 0xba3D9687Cf50fE253cd2e1cFeEdE1d6787344Ed5; address constant aLEND = 0x0000000000000000000000000000000000000000; address constant aLINK = 0xA64BD6C70Cb9051F6A9ba1F163Fdc07E0DfB5F84; address constant aMANA = 0x6FCE4A401B6B80ACe52baAefE4421Bd188e76F6f; address constant aMKR = 0x7deB5e830be29F91E298ba5FF1356BB7f8146998; address constant aREN = 0x69948cC03f478B95283F7dbf1CE764d0fc7EC54C; address constant aREP = 0x71010A9D003445aC60C4e6A7017c1E89A477B438; address constant aSNX = 0x328C4c80BC7aCa0834Db37e6600A6c49E12Da4DE; address constant aUNI = 0xB124541127A0A657f056D9Dd06188c4F1b0e5aab; address constant aWBTC = 0xFC4B8ED459e00e5400be803A9BB3954234FD50e3; address constant aYFI = 0x12e51E77DAAA58aA0E9247db7510Ea4B46F9bEAd; address constant aZRX = 0x6Fb0855c404E09c47C3fBCA25f08d4E41f9F062f; address constant cDAI = 0x5d3a536E4D6DbD6114cc1Ead35777bAB948E3643; address constant cUSDC = 0x39AA39c021dfbaE8faC545936693aC917d5E7563; address constant cUSDT = 0xf650C3d88D12dB855b8bf7D11Be6C55A4e07dCC9; address constant cETH = 0x4Ddc2D193948926D02f9B1fE9e1daa0718270ED5; address constant cWBTC = 0xC11b1268C1A384e55C48c2391d8d480264A3A7F4; address constant cBAT = 0x6C8c6b02E7b2BE14d4fA6022Dfd6d75921D90E4E; address constant cZRX = 0xB3319f5D18Bc0D84dD1b4825Dcde5d5f7266d407; address constant cUNI = 0x35A18000230DA775CAc24873d00Ff85BccdeD550; address constant cCOMP = 0x70e36f6BF80a52b3B46b3aF8e106CC0ed743E8e4; address constant COMP = 0xc00e94Cb662C3520282E6f5717214004A7f26888; address constant Aave_AAVE_LENDING_POOL_ADDRESSES_PROVIDER = 0x24a42fD28C976A61Df5D00D0599C34c4f90748c8; address constant Aave_AAVE_LENDING_POOL = 0x398eC7346DcD622eDc5ae82352F02bE94C62d119; address constant Aave_AAVE_LENDING_POOL_CORE = 0x3dfd23A6c5E8BbcFc9581d2E864a68feb6a076d3; address constant Balancer_FACTORY = 0x9424B1412450D0f8Fc2255FAf6046b98213B76Bd; address constant Compound_COMPTROLLER = 0x3d9819210A31b4961b30EF54bE2aeD79B9c9Cd3B; address constant Dydx_SOLO_MARGIN = 0x1E0447b19BB6EcFdAe1e4AE1694b0C3659614e4e; address constant Sushiswap_ROUTER02 = 0xd9e1cE17f2641f24aE83637ab66a2cca9C378B9F; address constant UniswapV2_ROUTER02 = 0x7a250d5630B4cF539739dF2C5dAcb4c659F2488D; }




library DydxFlashLoanAbstraction
{
	using SafeMath for uint256;
	function _estimateFlashLoanFee(address _token, uint256 _netAmount) internal pure returns (uint256 _feeAmount)
	{
		_token; _netAmount;  
		return 2;  
	}
	function _getFlashLoanLiquidity(address _token) internal view returns (uint256 _liquidityAmount)
	{
		address _solo = $.Dydx_SOLO_MARGIN;
		return IERC20(_token).balanceOf(_solo);
	}
	function _requestFlashLoan(address _token, uint256 _netAmount, bytes memory _context) internal returns (bool _success)
	{
		address _solo = $.Dydx_SOLO_MARGIN;
		uint256 _feeAmount = 2;
		uint256 _grossAmount = _netAmount.add(_feeAmount);
		uint256 _marketId = uint256(-1);
		uint256 _numMarkets = SoloMargin(_solo).getNumMarkets();
		for (uint256 _i = 0; _i < _numMarkets; _i++) {
			address _address = SoloMargin(_solo).getMarketTokenAddress(_i);
			if (_address == _token) {
				_marketId = _i;
				break;
			}
		}
		if (_marketId == uint256(-1)) return false;
		Account.Info[] memory _accounts = new Account.Info[](1);
		_accounts[0] = Account.Info({ owner: address(this), number: 1 });
		Actions.ActionArgs[] memory _actions = new Actions.ActionArgs[](3);
		_actions[0] = Actions.ActionArgs({
			actionType: Actions.ActionType.Withdraw,
			accountId: 0,
			amount: Types.AssetAmount({
				sign: false,
				denomination: Types.AssetDenomination.Wei,
				ref: Types.AssetReference.Delta,
				value: _netAmount
			}),
			primaryMarketId: _marketId,
			secondaryMarketId: 0,
			otherAddress: address(this),
			otherAccountId: 0,
			data: ""
		});
		_actions[1] = Actions.ActionArgs({
			actionType: Actions.ActionType.Call,
			accountId: 0,
			amount: Types.AssetAmount({
				sign: false,
				denomination: Types.AssetDenomination.Wei,
				ref: Types.AssetReference.Delta,
				value: 0
			}),
			primaryMarketId: 0,
			secondaryMarketId: 0,
			otherAddress: address(this),
			otherAccountId: 0,
			data: abi.encode(_token, _netAmount, _feeAmount, _context)
		});
		_actions[2] = Actions.ActionArgs({
			actionType: Actions.ActionType.Deposit,
			accountId: 0,
			amount: Types.AssetAmount({
				sign: true,
				denomination: Types.AssetDenomination.Wei,
				ref: Types.AssetReference.Delta,
				value: _grossAmount
			}),
			primaryMarketId: _marketId,
			secondaryMarketId: 0,
			otherAddress: address(this),
			otherAccountId: 0,
			data: ""
		});
		try SoloMargin(_solo).operate(_accounts, _actions) {
			return true;
		} catch (bytes memory  ) {
			return false;
		}
	}
	function _paybackFlashLoan(address _token, uint256 _grossAmount) internal
	{
		address _solo = $.Dydx_SOLO_MARGIN;
		Transfers._approveFunds(_token, _solo, _grossAmount);
	}
}