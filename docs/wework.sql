/*
 Navicat Premium Data Transfer

 Source Server         : 147.170
 Source Server Type    : MySQL
 Source Server Version : 80037 (8.0.37)
 Source Host           : 172.16.147.170:3306
 Source Schema         : rpa

 Target Server Type    : MySQL
 Target Server Version : 80037 (8.0.37)
 File Encoding         : 65001

 Date: 19/11/2025 23:09:11
*/

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ----------------------------
-- Table structure for dwd_m_wework_customer_tag
-- ----------------------------
DROP TABLE IF EXISTS `dwd_m_wework_customer_tag`;
CREATE TABLE `dwd_m_wework_customer_tag`  (
  `init_date` int NULL DEFAULT NULL COMMENT '交易日',
  `userid` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '成员UserID',
  `external_userid` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '外部联系人的userid',
  `type` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '标签类型，1-企业设置，2-用户自定义，3-规则组标签',
  `tag_id` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '标签id',
  `group_id` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '标签组id',
  `group_name` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '标签组名称',
  `tag_name` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '标签名',
  `update_at` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '更新时间'
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '企业微信客户标签信息表' ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for dwd_m_wework_customerinfo
-- ----------------------------
DROP TABLE IF EXISTS `dwd_m_wework_customerinfo`;
CREATE TABLE `dwd_m_wework_customerinfo`  (
  `init_date` int NULL DEFAULT NULL COMMENT '交易日',
  `userid` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '成员UserID',
  `remark` varchar(300) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '备注',
  `fund_account` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '资金账号',
  `description` varchar(600) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '描述',
  `createtime` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '添加时间',
  `remark_mobiles` varchar(200) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '备注手机号',
  `add_way` int NULL DEFAULT NULL COMMENT '添加方式',
  `oper_userid` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '发起添加的userid',
  `remark_corp_name` varchar(300) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '备注的企业名称',
  `state` varchar(300) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '企业自定义的state参数',
  `external_userid` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '外部联系人的userid',
  `name` varchar(300) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '外部联系人的名称',
  `type` int NULL DEFAULT NULL COMMENT '外部联系人的类型，1微信用户，2企微用户',
  `avatar` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '外部联系人头像',
  `corp_name` varchar(300) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '外部联系人所在企业的简称',
  `corp_full_name` varchar(600) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '外部联系人所在企业的主体名称',
  `gender` int NULL DEFAULT NULL COMMENT '外部联系人性别,0-未知 1-男性 2-女性',
  `external_profile` text CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL COMMENT '外部联系人自定义展示信息',
  `position` varchar(300) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '外部联系人职务信息',
  `unionid` varchar(300) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '外部联系人微信unionid',
  `update_at` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '更新时间'
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '企业微信客户信息表' ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for dwd_m_wework_deptinfo
-- ----------------------------
DROP TABLE IF EXISTS `dwd_m_wework_deptinfo`;
CREATE TABLE `dwd_m_wework_deptinfo`  (
  `init_date` int NULL DEFAULT NULL COMMENT '交易日',
  `id` int NULL DEFAULT NULL COMMENT '创建的部门id',
  `name` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '部门名称',
  `name_en` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '英文名称',
  `department_leader` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '部门负责人的UserID',
  `parentid` int NULL DEFAULT NULL COMMENT '父部门id',
  `orders` int NULL DEFAULT NULL COMMENT '在父部门中的次序值',
  `update_at` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '更新时间'
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '企业微信部门信息表' ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for dwd_m_wework_yginfo
-- ----------------------------
DROP TABLE IF EXISTS `dwd_m_wework_yginfo`;
CREATE TABLE `dwd_m_wework_yginfo`  (
  `init_date` int NULL DEFAULT NULL COMMENT '交易日',
  `userid` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '成员UserID',
  `name` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '成员名称',
  `department` int NULL DEFAULT NULL COMMENT '成员所属部门id列表',
  `orders` int NULL DEFAULT NULL COMMENT '部门内的排序值',
  `position` varchar(200) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '职务信息',
  `is_leader_in_dept` int NULL DEFAULT NULL COMMENT '表示在所在的部门内是否为部门负责人。0-否；1-是',
  `direct_leader` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '直属上级UserID',
  `telephone` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '座机',
  `alias` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '别名',
  `extattr` text CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL COMMENT '扩展属性',
  `status` int NULL DEFAULT NULL COMMENT '激活状态: 1=已激活，2=已禁用，4=未激活，5=退出企业。',
  `external_profile` text CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL COMMENT '成员对外属性',
  `main_department` int NULL DEFAULT NULL COMMENT '主部门',
  `enable` int NULL DEFAULT NULL COMMENT '启用/禁用成员。1表示启用成员，0表示禁用成员',
  `update_at` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NULL DEFAULT NULL COMMENT '更新时间'
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '企业微信员工信息表' ROW_FORMAT = Dynamic;

SET FOREIGN_KEY_CHECKS = 1;
