pragma solidity 0.4.24;
library SafeMath { function mul(uint256 a, uint256 b) internal pure returns (uint256 c) { if (a == 0) { return 0; } c = a * b; assert(c / a == b); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return a / b; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { assert(b <= a); return a - b; } function add(uint256 a, uint256 b) internal pure returns (uint256 c) { c = a + b; assert(c >= a); return c; } } contract Ownable { address public owner; event OwnershipRenounced(address indexed previousOwner); event OwnershipTransferred( address indexed previousOwner, address indexed newOwner ); constructor() public { owner = msg.sender; } modifier onlyOwner() { require(msg.sender == owner); _; } function renounceOwnership() public onlyOwner { emit OwnershipRenounced(owner); owner = address(0); } function transferOwnership(address _newOwner) public onlyOwner { _transferOwnership(_newOwner); } function _transferOwnership(address _newOwner) internal { require(_newOwner != address(0)); emit OwnershipTransferred(owner, _newOwner); owner = _newOwner; } } contract Destructible is Ownable { constructor() public payable { } function destroy() onlyOwner public { selfdestruct(owner); } function destroyAndSend(address _recipient) onlyOwner public { selfdestruct(_recipient); } } contract MarketSource is Destructible { using SafeMath for uint256; event LogExchangeRateReported( uint128 exchangeRate, uint128 volume24hrs, uint64 indexed timestampSec ); string public _name; uint128 private _exchangeRate; uint128 private _volume24hrs; uint64 private _timestampSec; uint64 public _reportExpirationTimeSec; constructor(string name, uint64 reportExpirationTimeSec) public { _name = name; _reportExpirationTimeSec = reportExpirationTimeSec; } function reportRate(uint128 exchangeRate, uint128 volume24hrs, uint64 timestampSec) external onlyOwner { require(exchangeRate > 0); require(volume24hrs > 0); _exchangeRate = exchangeRate; _volume24hrs = volume24hrs; _timestampSec = timestampSec; emit LogExchangeRateReported(exchangeRate, volume24hrs, timestampSec); } function getReport() public view returns (bool, uint256, uint256) { bool isFresh = (uint256(_timestampSec).add(_reportExpirationTimeSec) > now); return ( isFresh, uint256(_exchangeRate), uint256(_volume24hrs) ); } }


contract MarketOracle is Ownable {
    using SafeMath for uint256;
    MarketSource[] public _whitelist;
    event LogSourceAdded(MarketSource source);
    event LogSourceRemoved(MarketSource source);
    event LogSourceExpired(MarketSource source);
    function getPriceAnd24HourVolume()
        external
        returns (uint256, uint256)
    {
        uint256 volumeWeightedSum = 0;
        uint256 volumeSum = 0;
        uint256 partialRate = 0;
        uint256 partialVolume = 0;
        bool isSourceFresh = false;
        for (uint256 i = 0; i < _whitelist.length; i++) {
            (isSourceFresh, partialRate, partialVolume) = _whitelist[i].getReport();
            if (!isSourceFresh) {
                emit LogSourceExpired(_whitelist[i]);
                continue;
            }
            volumeWeightedSum = volumeWeightedSum.add(partialRate.mul(partialVolume));
            volumeSum = volumeSum.add(partialVolume);
        }
        uint256 exchangeRate = volumeWeightedSum.div(volumeSum);
        return (exchangeRate, volumeSum);
    }
    function addSource(MarketSource source)
        external
        onlyOwner
    {
        _whitelist.push(source);
        emit LogSourceAdded(source);
    }
    function removeSource(MarketSource source)
        external
        onlyOwner
    {
        for (uint256 i = 0; i < _whitelist.length; i++) {
            if (_whitelist[i] == source) {
                removeSourceAtIndex(i);
                break;
            }
        }
    }
    function removeDestructedSources()
        external
    {
        uint256 i = 0;
        while (i < _whitelist.length) {
            if (isContractDestructed(_whitelist[i])) {
                removeSourceAtIndex(i);
            } else {
                i++;
            }
        }
    }
    function whitelistSize()
        public
        view
        returns (uint256)
    {
        return _whitelist.length;
    }
    function isContractDestructed(address contractAddress)
        private
        view
        returns (bool)
    {
        uint256 size;
        assembly { size := extcodesize(contractAddress) }
        return size == 0;
    }
    function removeSourceAtIndex(uint256 index)
        private
    {
        emit LogSourceRemoved(_whitelist[index]);
        if (index != _whitelist.length-1) {
            _whitelist[index] = _whitelist[_whitelist.length-1];
        }
        _whitelist.length--;
    }
}