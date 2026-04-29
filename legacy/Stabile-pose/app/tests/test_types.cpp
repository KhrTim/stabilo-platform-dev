#include <gtest/gtest.h>
#include "core/types.hpp"

TEST(TypesTest, KeypointValid) {
    pose3d::Keypoint kp;
    EXPECT_FALSE(kp.valid());

    kp.confidence = 0.5f;
    EXPECT_TRUE(kp.valid());
}

TEST(TypesTest, SkeletonConnections) {
    EXPECT_EQ(pose3d::SKELETON_CONNECTIONS.size(), 19);
    EXPECT_EQ(pose3d::NUM_KEYPOINTS, 17);
}

TEST(TypesTest, KeypointNames) {
    EXPECT_EQ(pose3d::COCO_KEYPOINT_NAMES.size(), 17);
    EXPECT_STREQ(pose3d::COCO_KEYPOINT_NAMES[0], "nose");
    EXPECT_STREQ(pose3d::COCO_KEYPOINT_NAMES[16], "right_ankle");
}
