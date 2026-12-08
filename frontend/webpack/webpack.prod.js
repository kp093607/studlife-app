const { merge } = require("webpack-merge");
const MiniCssExtractPlugin = require("mini-css-extract-plugin");
const common = require("./webpack.common");

module.exports = merge(common, {
  mode: "production",
  devtool: "source-map",
  module: {
    rules: [
      {
        test: /\.css$/,
        use: [MiniCssExtractPlugin.loader, "css-loader"],
      },
    ],
  },
  plugins: [
    new MiniCssExtractPlugin({
      filename: "assets/css/[name].[contenthash:8].css",
      chunkFilename: "assets/css/[name].[contenthash:8].chunk.css",
    }),
  ],
  optimization: {
    splitChunks: {
      chunks: "all",
      maxInitialRequests: 6,
      cacheGroups: {
        reactCore: {
          test: /[\\/]node_modules[\\/](react|react-dom|react-router|react-router-dom|@reduxjs|react-redux)[\\/]/,
          name: "react-core",
          chunks: "all",
          priority: 20,
        },
        motion: {
          test: /[\\/]node_modules[\\/](framer-motion|gsap)[\\/]/,
          name: "motion-vendor",
          chunks: "all",
          priority: 15,
        },
        vendor: {
          test: /[\\/]node_modules[\\/]/,
          name: "vendors",
          chunks: "all",
          priority: 10,
        },
      },
    },
    runtimeChunk: "single",
  },
  performance: {
    hints: "warning",
    maxAssetSize: 550000,
    maxEntrypointSize: 950000,
  },
});
