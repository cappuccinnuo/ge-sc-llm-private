pragma solidity ^0.6.6;
library Math { function min(uint x, uint y) internal pure returns (uint z) { z = x < y ? x : y; } function sqrt(uint y) internal pure returns (uint z) { if (y > 3) { z = y; uint x = y / 2 + 1; while (x < z) { z = x; x = (y / x + x) / 2; } } else if (y != 0) { z = 1; } } } library SafeMath256 { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { return sub(a, b, "SafeMath: subtraction overflow"); } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return div(a, b, "SafeMath: division by zero"); } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); uint256 c = a / b; return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { return mod(a, b, "SafeMath: modulo by zero"); } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b != 0, errorMessage); return a % b; } } struct RatPrice { uint numerator; uint denominator; } library DecFloat32 { uint32 constant MantissaMask = (1<<27) - 1; uint32 constant MaxMantissa = 9999_9999; uint32 constant MinMantissa = 1000_0000; uint32 constant MinPrice = MinMantissa; uint32 constant MaxPrice = (31<<27)|MaxMantissa; function powSmall(uint32 i) internal pure returns (uint) { uint X = 2695994666777834996822029817977685892750687677375768584125520488993233305610; return (X >> (32*i)) & ((1<<32)-1); } function powBig(uint32 i) internal pure returns (uint) { uint Y = 3402823669209384634633746076162356521930955161600000001; return (Y >> (64*i)) & ((1<<64)-1); } function expandPrice(uint32 price32) internal pure returns (RatPrice memory) { uint s = price32&((1<<27)-1); uint32 a = price32 >> 27; RatPrice memory price; if(a >= 24) { uint32 b = a - 24; price.numerator = s * powSmall(b); price.denominator = 1; } else if(a == 23) { price.numerator = s; price.denominator = 1; } else { uint32 b = 22 - a; price.numerator = s; price.denominator = powSmall(b&0x7) * powBig(b>>3); } return price; } function getExpandPrice(uint price) internal pure returns(uint numerator, uint denominator) { uint32 m = uint32(price) & DecFloat32.MantissaMask; require(DecFloat32.MinMantissa <= m && m <= DecFloat32.MaxMantissa, "Invalid Price"); RatPrice memory actualPrice = DecFloat32.expandPrice(uint32(price)); return (actualPrice.numerator, actualPrice.denominator); } } interface IOneSwapFactory { event PairCreated(address indexed pair, address stock, address money, bool isOnlySwap); function createPair(address stock, address money, bool isOnlySwap) external returns (address pair); function setFeeTo(address) external; function setFeeToSetter(address) external; function setFeeBPS(uint32 bps) external; function allPairsLength() external view returns (uint); function feeTo() external view returns (address); function feeToSetter() external view returns (address); function feeBPS() external view returns (uint32); function getTokensFromPair(address pair) external view returns (address stock, address money); function tokensToPair(address stock, address money, bool isOnlySwap) external view returns (address pair); } interface IOneSwapPool { event Mint(address indexed sender, uint stockAndMoneyAmount, address indexed to); event Burn(address indexed sender, uint stockAndMoneyAmount, address indexed to); event Sync(uint reserveStockAndMoney); function getReserves() external view returns (uint112 reserveStock, uint112 reserveMoney, uint32 firstSellID); function getBooked() external view returns (uint112 bookedStock, uint112 bookedMoney, uint32 firstBuyID); function stock() external view returns (address); function money() external view returns (address); function mint(address to) external returns (uint liquidity); function burn(address to) external returns (uint stockAmount, uint moneyAmount); function skim(address to) external; function sync() external; } interface IOneSwapPair { event NewLimitOrder(uint data); event NewMarketOrder(uint data); event OrderChanged(uint data); event DealWithPool(uint data); event RemoveOrder(uint data); function getPrices() external view returns ( uint firstSellPriceNumerator, uint firstSellPriceDenominator, uint firstBuyPriceNumerator, uint firstBuyPriceDenominator, uint poolPriceNumerator, uint poolPriceDenominator); function getOrderList(bool isBuy, uint32 id, uint32 maxCount) external view returns (uint[] memory); function removeOrder(bool isBuy, uint32 id, uint72 positionID) external; function addLimitOrder(bool isBuy, address sender, uint64 amount, uint32 price32, uint32 id, uint72 prevKey) external payable; function addMarketOrder(address inputToken, address sender, uint112 inAmount, bool isLastSwap) external payable returns (uint); function calcStockAndMoney(uint64 amount, uint32 price32) external view returns (uint stockAmount, uint moneyAmount); } interface IERC20 { event Approval(address indexed owner, address indexed spender, uint value); event Transfer(address indexed from, address indexed to, uint value); function name() external view returns (string memory); function symbol() external view returns (string memory); function decimals() external view returns (uint8); function totalSupply() external view returns (uint); function balanceOf(address owner) external view returns (uint); function allowance(address owner, address spender) external view returns (uint); function approve(address spender, uint value) external returns (bool); function transfer(address to, uint value) external returns (bool); function transferFrom(address from, address to, uint value) external returns (bool); } interface IWETH { function deposit() external payable; function transfer(address to, uint value) external returns (bool); function withdraw(uint) external; }






abstract contract OneSwapERC20 is IERC20 {
    using SafeMath256 for uint;
    string private constant _NAME = "OneSwap-Liquidity-Share";
    uint8 private constant _DECIMALS = 18;
    uint  public override totalSupply;
    mapping(address => uint) public override balanceOf;
    mapping(address => mapping(address => uint)) public override allowance;
    function symbol() virtual external view override returns (string memory);
    function name() external view override returns (string memory) {
        return _NAME;
    }
    function decimals() external view override returns (uint8) {
        return _DECIMALS;
    }
    function _mint(address to, uint value) internal {
        totalSupply = totalSupply.add(value);
        balanceOf[to] = balanceOf[to].add(value);
        emit Transfer(address(0), to, value);
    }
    function _burn(address from, uint value) internal {
        balanceOf[from] = balanceOf[from].sub(value);
        totalSupply = totalSupply.sub(value);
        emit Transfer(from, address(0), value);
    }
    function _approve(address owner, address spender, uint value) private {
        allowance[owner][spender] = value;
        emit Approval(owner, spender, value);
    }
    function _transfer(address from, address to, uint value) private {
        balanceOf[from] = balanceOf[from].sub(value);
        balanceOf[to] = balanceOf[to].add(value);
        emit Transfer(from, to, value);
    }
    function approve(address spender, uint value) external override returns (bool) {
        _approve(msg.sender, spender, value);
        return true;
    }
    function transfer(address to, uint value) external override returns (bool) {
        _transfer(msg.sender, to, value);
        return true;
    }
    function transferFrom(address from, address to, uint value) external override returns (bool) {
        if (allowance[from][msg.sender] != uint(- 1)) {
            allowance[from][msg.sender] = allowance[from][msg.sender].sub(value);
        }
        _transfer(from, to, value);
        return true;
    }
}
struct Order {  
    address sender;  
    uint32 price;  
    uint64 amount;  
    uint32 nextID;  
}
struct Context {
    bool isLastSwap;
    bool isLimitOrder;
    uint32 newOrderID;
    uint remainAmount;
    uint32 firstID;
    uint32 firstBuyID;
    uint32 firstSellID;
    uint amountIntoPool;
    uint dealMoneyInBook;
    uint dealStockInBook;
    uint reserveMoney;
    uint reserveStock;
    uint bookedMoney;
    uint bookedStock;
    bool reserveChanged;
    bool hasDealtInOrderBook;
    Order order;
}
abstract contract OneSwapPool is OneSwapERC20, IOneSwapPool {
    using SafeMath256 for uint;
    uint private constant _MINIMUM_LIQUIDITY = 10 ** 3;
    bytes4 internal constant _SELECTOR = bytes4(keccak256(bytes("transfer(address,uint256)")));
    address internal immutable _immuWETH;
    address internal immutable _immuFactory;
    address internal immutable _immuMoneyToken;
    address internal immutable _immuStockToken;
    bool internal immutable _immuIsOnlySwap;
    uint internal _reserveStockAndMoneyAndFirstSellID;
    uint internal _bookedStockAndMoneyAndFirstBuyID;
    uint private _kLast;
    uint32 private constant _OS = 2;  
    uint32 private constant _LS = 3;  
    uint internal _unlocked = 1;
    modifier lock() {
        require(_unlocked == 1, "OneSwap: LOCKED");
        _unlocked = 0;
        _;
        _unlocked = 1;
    }
    function internalStatus() external view returns(uint[3] memory res) {
        res[0] = _reserveStockAndMoneyAndFirstSellID;
        res[1] = _bookedStockAndMoneyAndFirstBuyID;
        res[2] = _kLast;
    }
    function stock() external view override returns (address) {return _immuStockToken;}
    function money() external view override returns (address) {return _immuMoneyToken;}
    function getReserves() public override view returns (uint112 reserveStock, uint112 reserveMoney, uint32 firstSellID) {
        uint temp = _reserveStockAndMoneyAndFirstSellID;
        reserveStock = uint112(temp);
        reserveMoney = uint112(temp>>112);
        firstSellID = uint32(temp>>224);
    }
    function _setReserves(uint stockAmount, uint moneyAmount, uint32 firstSellID) internal {
        require(stockAmount < uint(1<<112) && moneyAmount < uint(1<<112), "OneSwap: OVERFLOW");
        uint temp = (moneyAmount<<112)|stockAmount;
        emit Sync(temp);
        temp = (uint(firstSellID)<<224)| temp;
        _reserveStockAndMoneyAndFirstSellID = temp;
    }
    function getBooked() public override view returns (uint112 bookedStock, uint112 bookedMoney, uint32 firstBuyID) {
        uint temp = _bookedStockAndMoneyAndFirstBuyID;
        bookedStock = uint112(temp);
        bookedMoney = uint112(temp>>112);
        firstBuyID = uint32(temp>>224);
    }
    function _setBooked(uint stockAmount, uint moneyAmount, uint32 firstBuyID) internal {
        require(stockAmount < uint(1<<112) && moneyAmount < uint(1<<112), "OneSwap: OVERFLOW");
        _bookedStockAndMoneyAndFirstBuyID = (uint(firstBuyID)<<224)|(moneyAmount<<112)|stockAmount;
    }
    function _safeTransfer(address token, address to, uint value) internal {
        (bool success, bytes memory data) = token.call(abi.encodeWithSelector(_SELECTOR, to, value));
        require(success && (data.length == 0 || abi.decode(data, (bool))), "OneSwap: TRANSFER_FAILED");
    }
    function _transferToken(address token, address to, uint amount, bool isLastPath) internal {
        if (token == _immuWETH && isLastPath) {
            IWETH(_immuWETH).withdraw(amount);
            _safeTransferETH(to, amount);
        } else {
            _safeTransfer(token, to, amount);
        }
    }
    function _safeTransferETH(address to, uint value) internal {
        (bool success,) = to.call{value : value}(new bytes(0));
        require(success, "OneSwap: ETH_TRANSFER_FAILED");
    }
    function _mintFee(uint112 _reserve0, uint112 _reserve1) private returns (bool feeOn) {
        address feeTo = IOneSwapFactory(_immuFactory).feeTo();
        feeOn = feeTo != address(0);
        uint kLast = _kLast;
        if (feeOn) {
            if (kLast != 0) {
                uint rootK = Math.sqrt(uint(_reserve0).mul(_reserve1));
                uint rootKLast = Math.sqrt(kLast);
                if (rootK > rootKLast) {
                    uint numerator = totalSupply.mul(rootK.sub(rootKLast)).mul(_OS);
                    uint denominator = rootK.mul(_LS).add(rootKLast.mul(_OS));
                    uint liquidity = numerator / denominator;
                    if (liquidity > 0) _mint(feeTo, liquidity);
                }
            }
        } else if (kLast != 0) {
            _kLast = 0;
        }
    }
    function mint(address to) external override lock returns (uint liquidity) {
        (uint112 reserveStock, uint112 reserveMoney, uint32 firstSellID) = getReserves();
        (uint112 bookedStock, uint112 bookedMoney, ) = getBooked();
        uint stockBalance = IERC20(_immuStockToken).balanceOf(address(this));
        uint moneyBalance = IERC20(_immuMoneyToken).balanceOf(address(this));
        require(stockBalance >= uint(bookedStock) + uint(reserveStock) &&
                moneyBalance >= uint(bookedMoney) + uint(reserveMoney), "OneSwap: INVALID_BALANCE");
        stockBalance -= uint(bookedStock);
        moneyBalance -= uint(bookedMoney);
        uint stockAmount = stockBalance - uint(reserveStock);
        uint moneyAmount = moneyBalance - uint(reserveMoney);
        bool feeOn = _mintFee(reserveStock, reserveMoney);
        uint _totalSupply = totalSupply;
        if (_totalSupply == 0) {
            liquidity = Math.sqrt(stockAmount.mul(moneyAmount)).sub(_MINIMUM_LIQUIDITY);
            _mint(address(0), _MINIMUM_LIQUIDITY);
        } else {
            liquidity = Math.min(stockAmount.mul(_totalSupply) / uint(reserveStock),
                                 moneyAmount.mul(_totalSupply) / uint(reserveMoney));
        }
        require(liquidity > 0, "OneSwap: INSUFFICIENT_MINTED");
        _mint(to, liquidity);
        _setReserves(stockBalance, moneyBalance, firstSellID);
        if (feeOn) _kLast = stockBalance.mul(moneyBalance);
        emit Mint(msg.sender, (moneyAmount<<112)|stockAmount, to);
    }
    function burn(address to) external override lock returns (uint stockAmount, uint moneyAmount) {
        (uint112 reserveStock, uint112 reserveMoney, uint32 firstSellID) = getReserves();
        (uint bookedStock, uint bookedMoney, ) = getBooked();
        uint stockBalance = IERC20(_immuStockToken).balanceOf(address(this)).sub(bookedStock);
        uint moneyBalance = IERC20(_immuMoneyToken).balanceOf(address(this)).sub(bookedMoney);
        require(stockBalance >= uint(reserveStock) && moneyBalance >= uint(reserveMoney), "OneSwap: INVALID_BALANCE");
        uint liquidity = balanceOf[address(this)];  
        bool feeOn = _mintFee(reserveStock, reserveMoney);
        uint _totalSupply = totalSupply;  
        stockAmount = liquidity.mul(stockBalance) / _totalSupply;
        moneyAmount = liquidity.mul(moneyBalance) / _totalSupply;
        require(stockAmount > 0 && moneyAmount > 0, "OneSwap: INSUFFICIENT_BURNED");
        balanceOf[address(this)] = 0;
        totalSupply = totalSupply.sub(liquidity);
        emit Transfer(address(this), address(0), liquidity);
        _safeTransfer(_immuStockToken, to, stockAmount);
        _safeTransfer(_immuMoneyToken, to, moneyAmount);
        stockBalance = stockBalance - stockAmount;
        moneyBalance = moneyBalance - moneyAmount;
        _setReserves(stockBalance, moneyBalance, firstSellID);
        if (feeOn) _kLast = stockBalance.mul(moneyBalance);
        emit Burn(msg.sender, (moneyAmount<<112)|stockAmount, to);
    }
    function skim(address to) external override lock {
        address _stock = _immuStockToken;
        address _money = _immuMoneyToken;
        (uint112 reserveStock, uint112 reserveMoney, ) = getReserves();
        (uint bookedStock, uint bookedMoney, ) = getBooked();
        uint balanceStock = IERC20(_stock).balanceOf(address(this));
        uint balanceMoney = IERC20(_money).balanceOf(address(this));
        require(balanceStock >= uint(bookedStock) + uint(reserveStock) &&
                balanceMoney >= uint(bookedMoney) + uint(reserveMoney), "OneSwap: INVALID_BALANCE");
        _safeTransfer(_stock, to, balanceStock-reserveStock-bookedStock);
        _safeTransfer(_money, to, balanceMoney-reserveMoney-bookedMoney);
    }
    function sync() external override lock {
        (, , uint32 firstSellID) = getReserves();
        (uint bookedStock, uint bookedMoney, ) = getBooked();
        uint balanceStock = IERC20(_immuStockToken).balanceOf(address(this));
        uint balanceMoney = IERC20(_immuMoneyToken).balanceOf(address(this));
        require(balanceStock >= bookedStock && balanceMoney >= bookedMoney, "OneSwap: INVALID_BALANCE");
        _setReserves(balanceStock-bookedStock, balanceMoney-bookedMoney, firstSellID);
    }
    constructor(address weth, address stockToken, address moneyToken, bool isOnlySwap) public {
        _immuFactory = msg.sender;
        _immuWETH = weth;
        _immuStockToken = stockToken;
        _immuMoneyToken = moneyToken;
        _immuIsOnlySwap = isOnlySwap;
    }
}
contract OneSwapPair is OneSwapPool, IOneSwapPair {
    uint[1<<22] private _sellOrders;
    uint[1<<22] private _buyOrders;
    uint32 private constant _MAX_ID = (1<<22)-1;  
    uint64 internal immutable _immuStockUnit;
    uint64 internal immutable _immuPriceMul;
    uint64 internal immutable _immuPriceDiv;
    constructor(address weth, address stockToken, address moneyToken, bool isOnlySwap, uint64 stockUnit, uint64 priceMul, uint64 priceDiv) public 
    OneSwapPool(weth, stockToken, moneyToken, isOnlySwap) {
        _immuStockUnit = stockUnit;
        _immuPriceMul = priceMul;
        _immuPriceDiv = priceDiv;
    }
    function _expandPrice(uint32 price32) private view returns (RatPrice memory price) {
        price = DecFloat32.expandPrice(price32);
        price.numerator *= _immuPriceMul;
        price.denominator *= _immuPriceDiv;
    }
    function symbol() external view override returns (string memory) {
        string memory s = IERC20(_immuStockToken).symbol();
        string memory m = IERC20(_immuMoneyToken).symbol();
        return string(abi.encodePacked(s, "/", m, "-Share"));   
    }
    function _emitNewLimitOrder(
        uint64 addressLow,  
        uint64 totalStockAmount,  
        uint64 remainedStockAmount,  
        uint32 price,  
        uint32 orderID,  
        bool isBuy  ) private {
        uint data = uint(addressLow);
        data = (data<<64) | uint(totalStockAmount);
        data = (data<<64) | uint(remainedStockAmount);
        data = (data<<32) | uint(price);
        data = (data<<32) | uint(orderID<<8);
        if(isBuy) {
            data = data | 1;
        }
        emit NewLimitOrder(data);
    }
    function _emitNewMarketOrder(
        uint136 addressLow,  
        uint112 amount,  
        bool isBuy  ) private {
        uint data = uint(addressLow);
        data = (data<<112) | uint(amount);
        data = data<<8;
        if(isBuy) {
            data = data | 1;
        }
        emit NewMarketOrder(data);
    }
    function _emitOrderChanged(
        uint64 makerLastAmount,  
        uint64 makerDealAmount,  
        uint32 makerOrderID,  
        bool isBuy  ) private {
        uint data = uint(makerLastAmount);
        data = (data<<64) | uint(makerDealAmount);
        data = (data<<32) | uint(makerOrderID<<8);
        if(isBuy) {
            data = data | 1;
        }
        emit OrderChanged(data);
    }
    function _emitDealWithPool(
        uint112 inAmount,  
        uint112 outAmount, 
        bool isBuy ) private {
        uint data = uint(inAmount);
        data = (data<<112) | uint(outAmount);
        data = data<<8;
        if(isBuy) {
            data = data | 1;
        }
        emit DealWithPool(data);
    }
    function _emitRemoveOrder(
        uint64 remainStockAmount,  
        uint32 orderID,  
        bool isBuy  ) private {
        uint data = uint(remainStockAmount);
        data = (data<<32) | uint(orderID<<8);
        if(isBuy) {
            data = data | 1;
        }
        emit RemoveOrder(data);
    }
    function _order2uint(Order memory order) internal pure returns (uint) {
        uint n = uint(order.sender);
        n = (n<<32) | order.price;
        n = (n<<42) | order.amount;
        n = (n<<22) | order.nextID;
        return n;
    }
    function _uint2order(uint n) internal pure returns (Order memory) {
        Order memory order;
        order.nextID = uint32(n & ((1<<22)-1));
        n = n >> 22;
        order.amount = uint64(n & ((1<<42)-1));
        n = n >> 42;
        order.price = uint32(n & ((1<<32)-1));
        n = n >> 32;
        order.sender = address(n);
        return order;
    }
    function _hasOrder(bool isBuy, uint32 id) internal view returns (bool) {
        if(isBuy) {
            return _buyOrders[id] != 0;
        } else {
            return _sellOrders[id] != 0;
        }
    }
    function _getOrder(bool isBuy, uint32 id) internal view returns (Order memory order, bool findIt) {
        if(isBuy) {
            order = _uint2order(_buyOrders[id]);
            return (order, order.price != 0);
        } else {
            order = _uint2order(_sellOrders[id]);
            return (order, order.price != 0);
        }
    }
    function _setOrder(bool isBuy, uint32 id, Order memory order) internal {
        if(isBuy) {
            _buyOrders[id] = _order2uint(order);
        } else {
            _sellOrders[id] = _order2uint(order);
        }
    }
    function _deleteOrder(bool isBuy, uint32 id) internal {
        if(isBuy) {
            delete _buyOrders[id];
        } else {
            delete _sellOrders[id];
        }
    }
    function _getFirstOrderID(Context memory ctx, bool isBuy) internal pure returns (uint32) {
        if(isBuy) {
            return ctx.firstBuyID;
        }
        return ctx.firstSellID;
    }
    function _setFirstOrderID(Context memory ctx, bool isBuy, uint32 id) internal pure {
        if(isBuy) {
            ctx.firstBuyID = id;
        } else {
            ctx.firstSellID = id;
        }
    }
    function removeOrder(bool isBuy, uint32 id, uint72 prevKey) external override lock {
        Context memory ctx;
        (ctx.bookedStock, ctx.bookedMoney, ctx.firstBuyID) = getBooked();
        if(!isBuy) {
            (ctx.reserveStock, ctx.reserveMoney, ctx.firstSellID) = getReserves();
        }
        Order memory order = _removeOrderFromBook(ctx, isBuy, id, prevKey);  
        require(msg.sender == order.sender, "OneSwap: NOT_OWNER");
        uint stockAmount = uint(order.amount)  * uint(_immuStockUnit) ;
        if(isBuy) {
            RatPrice memory price = _expandPrice(order.price);
            uint moneyAmount = stockAmount * price.numerator  / price.denominator;
            ctx.bookedMoney -= moneyAmount;
            _transferToken(_immuMoneyToken, order.sender, moneyAmount, true);
        } else {
            ctx.bookedStock -= stockAmount;
            _transferToken(_immuStockToken, order.sender, stockAmount, true);
        }
        _setBooked(ctx.bookedStock, ctx.bookedMoney, ctx.firstBuyID);
    }
    function _removeOrderFromBook(Context memory ctx, bool isBuy,
                                 uint32 id, uint72 prevKey) internal returns (Order memory) {
        (Order memory order, bool ok) = _getOrder(isBuy, id);
        require(ok, "OneSwap: NO_SUCH_ORDER");
        if(prevKey == 0) {
            uint32 firstID = _getFirstOrderID(ctx, isBuy);
            require(id == firstID, "OneSwap: NOT_FIRST");
            _setFirstOrderID(ctx, isBuy, order.nextID);
            if(!isBuy) {
                _setReserves(ctx.reserveStock, ctx.reserveMoney, ctx.firstSellID);
            }
        } else {
            (uint32 currID, Order memory prevOrder, bool findIt) = _getOrder3Times(isBuy, prevKey);
            require(findIt, "OneSwap: INVALID_POSITION");
            while(prevOrder.nextID != id) {
                currID = prevOrder.nextID;
                require(currID != 0, "OneSwap: REACH_END");
                (prevOrder, ) = _getOrder(isBuy, currID);
            }
            prevOrder.nextID = order.nextID;
            _setOrder(isBuy, currID, prevOrder);
        }
        _emitRemoveOrder(order.amount, id, isBuy);
        _deleteOrder(isBuy, id);
        return order;
    }
    function _insertOrderAtHead(Context memory ctx, bool isBuy, Order memory order, uint32 id) private {
        order.nextID = _getFirstOrderID(ctx, isBuy);
        _setOrder(isBuy, id, order);
        _setFirstOrderID(ctx, isBuy, id);
    }
    function _getOrder3Times(bool isBuy, uint72 prevKey) private view returns (
        uint32 currID, Order memory prevOrder, bool findIt) {
        currID = uint32(prevKey&_MAX_ID);
        (prevOrder, findIt) = _getOrder(isBuy, currID);
        if(!findIt) {
            currID = uint32((prevKey>>24)&_MAX_ID);
            (prevOrder, findIt) = _getOrder(isBuy, currID);
            if(!findIt) {
                currID = uint32((prevKey>>48)&_MAX_ID);
                (prevOrder, findIt) = _getOrder(isBuy, currID);
            }
        }
    }
    function _insertOrderFromGivenPos(bool isBuy, Order memory order,
                                     uint32 id, uint72 prevKey) private returns (bool inserted) {
        (uint32 currID, Order memory prevOrder, bool findIt) = _getOrder3Times(isBuy, prevKey);
        if(!findIt) {
            return false;
        }
        return _insertOrder(isBuy, order, prevOrder, id, currID);
    }
    function _insertOrderFromHead(Context memory ctx, bool isBuy, Order memory order,
                                 uint32 id) private returns (bool inserted) {
        uint32 firstID = _getFirstOrderID(ctx, isBuy);
        bool canBeFirst = (firstID == 0);
        Order memory firstOrder;
        if(!canBeFirst) {
            (firstOrder, ) = _getOrder(isBuy, firstID);
            canBeFirst = (isBuy && (firstOrder.price < order.price)) ||
                (!isBuy && (firstOrder.price > order.price));
        }
        if(canBeFirst) {
            order.nextID = firstID;
            _setOrder(isBuy, id, order);
            _setFirstOrderID(ctx, isBuy, id);
            return true;
        }
        return _insertOrder(isBuy, order, firstOrder, id, firstID);
    }
    function _insertOrder(bool isBuy, Order memory order, Order memory prevOrder,
                         uint32 id, uint32 currID) private returns (bool inserted) {
        while(currID != 0) {
            bool canFollow = (isBuy && (order.price <= prevOrder.price)) ||
                (!isBuy && (order.price >= prevOrder.price));
            if(!canFollow) {break;} 
            Order memory nextOrder;
            if(prevOrder.nextID != 0) {
                (nextOrder, ) = _getOrder(isBuy, prevOrder.nextID);
                bool canPrecede = (isBuy && (nextOrder.price < order.price)) ||
                    (!isBuy && (nextOrder.price > order.price));
                canFollow = canFollow && canPrecede;
            }
            if(canFollow) {
                order.nextID = prevOrder.nextID;
                _setOrder(isBuy, id, order);
                prevOrder.nextID = id;
                _setOrder(isBuy, currID, prevOrder);
                return true;
            }
            currID = prevOrder.nextID;
            prevOrder = nextOrder;
        }
        return false;
    }
    function getPrices() external override view returns (
        uint firstSellPriceNumerator,
        uint firstSellPriceDenominator,
        uint firstBuyPriceNumerator,
        uint firstBuyPriceDenominator,
        uint poolPriceNumerator,
        uint poolPriceDenominator) {
        (uint112 reserveStock, uint112 reserveMoney, uint32 firstSellID) = getReserves();
        poolPriceNumerator = uint(reserveMoney);
        poolPriceDenominator = uint(reserveStock);
        firstSellPriceNumerator = 0;
        firstSellPriceDenominator = 0;
        firstBuyPriceNumerator = 0;
        firstBuyPriceDenominator = 0;
        if(firstSellID!=0) {
            uint order = _sellOrders[firstSellID];
            RatPrice memory price = _expandPrice(uint32(order>>64));
            firstSellPriceNumerator = price.numerator;
            firstSellPriceDenominator = price.denominator;
        }
        uint32 id = uint32(_bookedStockAndMoneyAndFirstBuyID>>224);
        if(id!=0) {
            uint order = _buyOrders[id];
            RatPrice memory price = _expandPrice(uint32(order>>64));
            firstBuyPriceNumerator = price.numerator;
            firstBuyPriceDenominator = price.denominator;
        }
    }
    function getOrderList(bool isBuy, uint32 id, uint32 maxCount) external override view returns (uint[] memory) {
        if(id == 0) {
            if(isBuy) {
                id = uint32(_bookedStockAndMoneyAndFirstBuyID>>224);
            } else {
                id = uint32(_reserveStockAndMoneyAndFirstSellID>>224);
            }
        }
        uint[1<<22] storage orderbook;
        if(isBuy) {
            orderbook = _buyOrders;
        } else {
            orderbook = _sellOrders;
        }
        uint order = (block.number<<24) | id;
        uint addrOrig;  
        uint addrLen;  
        uint addrStart;  
        uint addrEnd;  
        uint count = 0;  
        assembly {
            addrOrig := mload(0x40)  
            mstore(addrOrig, 32)  
        }
        addrLen = addrOrig + 32;
        addrStart = addrLen + 32;
        addrEnd = addrStart;
        while(count < maxCount) {
            assembly {
                mstore(addrEnd, order)  
            }
            addrEnd += 32;
            count++;
            if(id == 0) {break;}
            order = orderbook[id];
            require(order!=0, "OneSwap: INCONSISTENT_BOOK");
            id = uint32(order&_MAX_ID);
        }
        assembly {
            mstore(addrLen, count)  
            let byteCount := sub(addrEnd, addrOrig)
            return(addrOrig, byteCount)
        }
    }
    function _getUnusedOrderID(bool isBuy, uint32 id) internal view returns (uint32) {
        if(id == 0) {  
            id = 1;
        }
        for(uint32 i = 0; i < 100 && id <= _MAX_ID; i++) {  
            if(!_hasOrder(isBuy, id)) {
                return id;
            }
            id++;
        }
        require(false, "OneSwap: CANNOT_FIND_VALID_ID");
        return 0;
    }
    function calcStockAndMoney(uint64 amount, uint32 price32) external view override returns (uint stockAmount, uint moneyAmount) {
        (stockAmount, moneyAmount, ) = _calcStockAndMoney(amount, price32);
    }
    function _calcStockAndMoney(uint64 amount, uint32 price32) private view returns (uint stockAmount, uint moneyAmount, RatPrice memory price) {
        price = _expandPrice(price32);
        stockAmount = uint(amount)  * uint(_immuStockUnit) ;
        moneyAmount = stockAmount * price.numerator  /price.denominator;
    }
    function addLimitOrder(bool isBuy, address sender, uint64 amount, uint32 price32,
                           uint32 id, uint72 prevKey) external payable override lock {
        require(_immuIsOnlySwap == false, "OneSwap: LIMIT_ORDER_NOT_SUPPORTED");
        Context memory ctx;
        ctx.hasDealtInOrderBook = false;
        ctx.isLimitOrder = true;
        ctx.isLastSwap = true;
        ctx.order.sender = sender;
        ctx.order.amount = amount;
        ctx.order.price = price32;
        ctx.newOrderID = _getUnusedOrderID(isBuy, id);
        RatPrice memory price;
        { 
            require((amount >> 42) == 0, "OneSwap: INVALID_AMOUNT");
            uint32 m = price32 & DecFloat32.MantissaMask;
            require(DecFloat32.MinMantissa <= m && m <= DecFloat32.MaxMantissa, "OneSwap: INVALID_PRICE");
            uint stockAmount;
            uint moneyAmount;
            (stockAmount, moneyAmount, price) = _calcStockAndMoney(amount, price32);
            if(isBuy) {
                ctx.remainAmount = moneyAmount;
            } else {
                ctx.remainAmount = stockAmount;
            }
        }
        require(ctx.remainAmount < uint(1<<112), "OneSwap: OVERFLOW");
        (ctx.reserveStock, ctx.reserveMoney, ctx.firstSellID) = getReserves();
        (ctx.bookedStock, ctx.bookedMoney, ctx.firstBuyID) = getBooked();
        _checkRemainAmount(ctx, isBuy);
        if(prevKey != 0) {  
            bool inserted = _insertOrderFromGivenPos(isBuy, ctx.order, ctx.newOrderID, prevKey);
            if(inserted) {  
                _emitNewLimitOrder(uint64(ctx.order.sender), amount, amount, price32, ctx.newOrderID, isBuy);
                if(isBuy) {
                    ctx.bookedMoney += ctx.remainAmount;
                } else {
                    ctx.bookedStock += ctx.remainAmount;
                }
                _setBooked(ctx.bookedStock, ctx.bookedMoney, ctx.firstBuyID);
                if(ctx.reserveChanged) {
                    _setReserves(ctx.reserveStock, ctx.reserveMoney, ctx.firstSellID);
                }
                return;
            }
        }
        _addOrder(ctx, isBuy, price);
    }
    function addMarketOrder(address inputToken, address sender,
                            uint112 inAmount, bool isLastSwap) external payable override lock returns (uint) {
        require(inputToken == _immuMoneyToken || inputToken == _immuStockToken, "OneSwap: INVALID_TOKEN");
        bool isBuy = inputToken == _immuMoneyToken;
        Context memory ctx;
        ctx.hasDealtInOrderBook = false;
        ctx.isLimitOrder = false;
        ctx.isLastSwap = isLastSwap;
        ctx.remainAmount = inAmount;
        (ctx.reserveStock, ctx.reserveMoney, ctx.firstSellID) = getReserves();
        (ctx.bookedStock, ctx.bookedMoney, ctx.firstBuyID) = getBooked();
        _checkRemainAmount(ctx, isBuy);
        ctx.order.sender = sender;
        if(isBuy) {
            ctx.order.price = DecFloat32.MaxPrice;
        } else {
            ctx.order.price = DecFloat32.MinPrice;
        }
        RatPrice memory price = _expandPrice(ctx.order.price);
        _emitNewMarketOrder(uint136(ctx.order.sender), inAmount, isBuy);
        return _addOrder(ctx, isBuy, price);
    }
    function _checkRemainAmount(Context memory ctx, bool isBuy) private {
        if(msg.value != 0) {
            IWETH(_immuWETH).deposit{value: msg.value}();
        }
        ctx.reserveChanged = false;
        uint diff;
        if(isBuy) {
            uint balance = IERC20(_immuMoneyToken).balanceOf(address(this));
            require(balance >= ctx.bookedMoney + ctx.reserveMoney, "OneSwap: MONEY_MISMATCH");
            diff = balance - ctx.bookedMoney - ctx.reserveMoney;
            if(ctx.remainAmount < diff) {
                ctx.reserveMoney += (diff - ctx.remainAmount);
                ctx.reserveChanged = true;
            }
        } else {
            uint balance = IERC20(_immuStockToken).balanceOf(address(this));
            require(balance >= ctx.bookedStock + ctx.reserveStock, "OneSwap: STOCK_MISMATCH");
            diff = balance - ctx.bookedStock - ctx.reserveStock;
            if(ctx.remainAmount < diff) {
                ctx.reserveStock += (diff - ctx.remainAmount);
                ctx.reserveChanged = true;
            }
        }
        require(ctx.remainAmount <= diff, "OneSwap: DEPOSIT_NOT_ENOUGH");
    }
    function _addOrder(Context memory ctx, bool isBuy, RatPrice memory price) private returns (uint) {
        (ctx.dealMoneyInBook, ctx.dealStockInBook) = (0, 0);
        ctx.firstID = _getFirstOrderID(ctx, !isBuy);
        uint32 currID = ctx.firstID;
        ctx.amountIntoPool = 0;
        while(currID != 0) {  
            (Order memory orderInBook, ) = _getOrder(!isBuy, currID);
            bool canDealInOrderBook = (isBuy && (orderInBook.price <= ctx.order.price)) ||
                (!isBuy && (orderInBook.price >= ctx.order.price));
            if(!canDealInOrderBook) {break;}  
            RatPrice memory priceInBook = _expandPrice(orderInBook.price);
            bool allDeal = _tryDealInPool(ctx, isBuy, priceInBook);
            if(allDeal) {break;}
            _dealInOrderBook(ctx, isBuy, currID, orderInBook, priceInBook);
            if(orderInBook.amount != 0) {
                _setOrder(!isBuy, currID, orderInBook);
                break;
            }
            _deleteOrder(!isBuy, currID);
            currID = orderInBook.nextID;
        }
        if(ctx.isLimitOrder) {
            _tryDealInPool(ctx, isBuy, price);
        } else {
            ctx.amountIntoPool += ctx.remainAmount;  
            ctx.remainAmount = 0;
        }
        if(ctx.firstID != currID) {  
            _setFirstOrderID(ctx, !isBuy, currID);
        }
        uint amountToTaker = _dealWithPoolAndCollectFee(ctx, isBuy);
        if(ctx.isLimitOrder) {
            _insertOrderToBook(ctx, isBuy, price);
        }   
        if(isBuy) {
            ctx.bookedStock -= ctx.dealStockInBook;  
        } else {
            ctx.bookedMoney -= ctx.dealMoneyInBook;  
        }
        _setBooked(ctx.bookedStock, ctx.bookedMoney, ctx.firstBuyID);
        _setReserves(ctx.reserveStock, ctx.reserveMoney, ctx.firstSellID);
        return amountToTaker;
    }
    function _intopoolAmountTillPrice(bool isBuy, uint reserveMoney, uint reserveStock,
                                     RatPrice memory price) private pure returns (uint result) {
        uint numerator = reserveMoney  * price.denominator ;
        uint denominator = reserveStock  * price.numerator ;
        if(isBuy) {  
            (numerator, denominator) = (denominator, numerator);
        }
        numerator = numerator.mul(1<<32);
        uint quotient = numerator / denominator;
        uint root = Math.sqrt(quotient);  
        uint diff = 0;
        if(root <= (1<<16)) {
            return 0;
        } else {
            diff = root - (1<<16);   
        }
        if(isBuy) {
            result = reserveMoney * diff;
        } else {
            result = reserveStock * diff;
        }
        result /= (1<<16);
        return result;
    }
    function _tryDealInPool(Context memory ctx, bool isBuy, RatPrice memory price) private view returns (bool) {
        uint currTokenCanTrade = _intopoolAmountTillPrice(isBuy, ctx.reserveMoney, ctx.reserveStock, price);
        require(currTokenCanTrade < uint(1<<112), "OneSwap: CURR_TOKEN_TOO_LARGE");
        if(!isBuy) {
            currTokenCanTrade /= _immuStockUnit;  
            currTokenCanTrade *= _immuStockUnit;
        }
        if(currTokenCanTrade > ctx.amountIntoPool) {
            uint diffTokenCanTrade = currTokenCanTrade - ctx.amountIntoPool;
            bool allDeal = diffTokenCanTrade >= ctx.remainAmount;
            if(allDeal) {
                diffTokenCanTrade = ctx.remainAmount;
            }
            ctx.amountIntoPool += diffTokenCanTrade;
            ctx.remainAmount -= diffTokenCanTrade;
            return allDeal;
        }
        return false;
    }
    function _dealInOrderBook(Context memory ctx, bool isBuy, uint32 currID,
                             Order memory orderInBook, RatPrice memory priceInBook) internal {
        ctx.hasDealtInOrderBook = true;
        uint stockAmount;
        if(isBuy) {
            uint a = ctx.remainAmount  * priceInBook.denominator ;
            uint b = priceInBook.numerator  * _immuStockUnit ;
            stockAmount = a/b;
        } else {
            stockAmount = ctx.remainAmount/_immuStockUnit;
        }
        if(uint(orderInBook.amount) < stockAmount) {
            stockAmount = uint(orderInBook.amount);
        }
        require(stockAmount < (1<<42), "OneSwap: STOCK_TOO_LARGE");
        uint stockTrans = stockAmount  * _immuStockUnit ;
        uint moneyTrans = stockTrans * priceInBook.numerator  / priceInBook.denominator ;
        _emitOrderChanged(orderInBook.amount, uint64(stockAmount), currID, isBuy);
        orderInBook.amount -= uint64(stockAmount);
        if(isBuy) {  
            ctx.remainAmount -= moneyTrans;
        } else {
            ctx.remainAmount -= stockTrans;
        }
        ctx.dealStockInBook += stockTrans;
        ctx.dealMoneyInBook += moneyTrans;
        if(isBuy) {
            _transferToken(_immuMoneyToken, orderInBook.sender, moneyTrans, true);
        } else {
            _transferToken(_immuStockToken, orderInBook.sender, stockTrans, true);
        }
    }
    function _dealWithPoolAndCollectFee(Context memory ctx, bool isBuy) internal returns (uint) {
        (uint outpoolTokenReserve, uint inpoolTokenReserve, uint otherToTaker) = (
              ctx.reserveMoney, ctx.reserveStock, ctx.dealMoneyInBook);
        if(isBuy) {
            (outpoolTokenReserve, inpoolTokenReserve, otherToTaker) = (
                ctx.reserveStock, ctx.reserveMoney, ctx.dealStockInBook);
        }
        uint outAmount = (outpoolTokenReserve*ctx.amountIntoPool)/(inpoolTokenReserve+ctx.amountIntoPool);
        if(ctx.amountIntoPool > 0) {
            _emitDealWithPool(uint112(ctx.amountIntoPool), uint112(outAmount), isBuy);
        }
        uint32 feeBPS = IOneSwapFactory(_immuFactory).feeBPS();
        uint amountToTaker = outAmount + otherToTaker;
        require(amountToTaker < uint(1<<112), "OneSwap: AMOUNT_TOO_LARGE");
        uint fee = amountToTaker * feeBPS / 10000;
        amountToTaker -= fee;
        if(isBuy) {
            ctx.reserveMoney = ctx.reserveMoney + ctx.amountIntoPool;
            ctx.reserveStock = ctx.reserveStock - outAmount + fee;
        } else {
            ctx.reserveMoney = ctx.reserveMoney - outAmount + fee;
            ctx.reserveStock = ctx.reserveStock + ctx.amountIntoPool;
        }
        address token = _immuMoneyToken;
        if(isBuy) {
            token = _immuStockToken;
        }
        _transferToken(token, ctx.order.sender, amountToTaker, ctx.isLastSwap);
        return amountToTaker;
    }
    function _insertOrderToBook(Context memory ctx, bool isBuy, RatPrice memory price) internal {
        (uint smallAmount, uint moneyAmount, uint stockAmount) = (0, 0, 0);
        if(isBuy) {
            uint tempAmount1 = ctx.remainAmount   * price.denominator  ;
            uint temp = _immuStockUnit * price.numerator ;
            stockAmount = tempAmount1 / temp;
            uint tempAmount2 = stockAmount * temp;  
            moneyAmount = (tempAmount2+price.denominator-1)/price.denominator;  
            if(ctx.remainAmount > moneyAmount) {
                smallAmount = ctx.remainAmount - moneyAmount;
            } else {
                moneyAmount = ctx.remainAmount;
            }  
        } else {
            stockAmount = ctx.remainAmount / _immuStockUnit;
        }
        ctx.reserveMoney += smallAmount;  
        _emitNewLimitOrder(uint64(ctx.order.sender), ctx.order.amount, uint64(stockAmount),
                           ctx.order.price, ctx.newOrderID, isBuy);
        if(stockAmount != 0) {
            ctx.order.amount = uint64(stockAmount);
            if(ctx.hasDealtInOrderBook) {
                _insertOrderAtHead(ctx, isBuy, ctx.order, ctx.newOrderID);
            } else {
                _insertOrderFromHead(ctx, isBuy, ctx.order, ctx.newOrderID);
            }
        }
        if(isBuy) {
            ctx.bookedMoney += moneyAmount;
        } else {
            ctx.bookedStock += ctx.remainAmount;
        }
    }
    receive() external payable {
        assert(msg.sender == _immuWETH);  
    }
}
contract OneSwapFactoryTEST {
    address public feeTo;
    address public feeToSetter;
    address public weth;
    mapping(address => mapping(address => address)) public pairs;
    address[] public allPairs;
    event PairCreated(address indexed stock, address indexed money, address pair, uint);
    function createPair(address stock, address money) external {
        require(stock != money, "OneSwap: IDENTICAL_ADDRESSES");
        require(stock != address(0) && money != address(0), "OneSwap: ZERO_ADDRESS");
        require(pairs[stock][money] == address(0), "OneSwap: PAIR_EXISTS");  
        uint8 dec = IERC20(stock).decimals();
        require(25 >= dec && dec >= 6, "OneSwap: DECIMALS_NOT_SUPPORTED");
        dec -= 6;
        bytes32 salt = keccak256(abi.encodePacked(stock, money));
        OneSwapPair oneswap = new OneSwapPair{salt: salt}(weth, stock, money, false, 1 , 1, 1);
        address pair = address(oneswap);
        pairs[stock][money] = pair;
        allPairs.push(pair);
        emit PairCreated(stock, money, pair, allPairs.length);
    }
    function allPairsLength() external view returns (uint) {
        return allPairs.length;
    }
    function feeBPS() external pure returns (uint32) {
        return 30;
    }
}