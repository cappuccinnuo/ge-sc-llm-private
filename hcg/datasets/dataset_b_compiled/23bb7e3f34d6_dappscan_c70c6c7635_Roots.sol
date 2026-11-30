pragma solidity ^0.6.0;
library Babylonian { function sqrt(uint y) internal pure returns (uint z) { if (y > 3) { z = y; uint x = y / 2 + 1; while (x < z) { z = x; x = (y / x + x) / 2; } } else if (y != 0) { z = 1; } } }
library Roots {
    function cubeRoot(uint y) internal pure returns (uint z) {
        if (y > 7) {
            z = y;
            uint x = y / 3 + 1;
            while (x < z) {
                z = x;
                x = (y / (x * x) + (2 * x)) / 3;
            }
        } else if (y != 0) {
            z = 1;
        }
    }
    function threeHalfsRoot(uint x) internal pure returns (uint) {
        return sqrt(x) ** 3;
    }
    function twoThirdsRoot(uint x) internal pure returns (uint) {
        return cubeRoot(x) ** 2;
    }
    function sqrt(uint y) internal pure returns (uint) {
        return Babylonian.sqrt(y);
    }
}