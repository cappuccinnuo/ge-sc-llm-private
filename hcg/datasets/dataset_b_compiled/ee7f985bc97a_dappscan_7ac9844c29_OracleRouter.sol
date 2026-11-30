pragma solidity 0.5.11;
interface AggregatorV3Interface { function decimals() external view returns (uint8); function description() external view returns (string memory); function version() external view returns (uint256); function getRoundData(uint80 _roundId) external view returns ( uint80 roundId, int256 answer, uint256 startedAt, uint256 updatedAt, uint80 answeredInRound ); function latestRoundData() external view returns ( uint80 roundId, int256 answer, uint256 startedAt, uint256 updatedAt, uint80 answeredInRound ); } interface IOracle { function price(address asset) external view returns (uint256); }

contract OracleRouterBase is IOracle {
    uint256 constant MIN_DRIFT = uint256(70000000);
    uint256 constant MAX_DRIFT = uint256(130000000);
    function feed(address asset) internal view returns (address);
    function price(address asset) external view returns (uint256) {
        address _feed = feed(asset);
        require(_feed != address(0), "Asset not available");
        (
            uint80 roundID,
            int256 _iprice,
            uint256 startedAt,
            uint256 timeStamp,
            uint80 answeredInRound
        ) = AggregatorV3Interface(_feed).latestRoundData();
        uint256 _price = uint256(_iprice);
        require(_price <= MAX_DRIFT, "Oracle: Price exceeds max");
        require(_price >= MIN_DRIFT, "Oracle: Price under min");
        return uint256(_price);
    }
}
contract OracleRouter is OracleRouterBase {
    function feed(address asset) internal view returns (address) {
        if (asset == address(0x6B175474E89094C44Da98b954EedeAC495271d0F)) {
            return address(0xAed0c38402a5d19df6E4c03F4E2DceD6e29c1ee9);
        } else if (
            asset == address(0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48)
        ) {
            return address(0x8fFfFfd4AfB6115b954Bd326cbe7B4BA576818f6);
        } else if (
            asset == address(0xdAC17F958D2ee523a2206206994597C13D831ec7)
        ) {
            return address(0x3E7d1eAB13ad0104d2750B8863b489D65364e32D);
        } else {
            require(false, "Asset not available");
        }
    }
}
contract OracleRouterDev is OracleRouterBase {
    mapping(address => address) public assetToFeed;
    function setFeed(address _asset, address _feed) external {
        assetToFeed[_asset] = _feed;
    }
    function feed(address asset) internal view returns (address) {
        return assetToFeed[asset];
    }
}