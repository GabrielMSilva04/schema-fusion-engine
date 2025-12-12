# Requirements Analysis: SchemaFusion vs EasyBDI 2.0

This document analyzes the requirements based on:
1. **EasyBDI Paper** (p190.pdf) - State-of-the-art reference
2. **Assignment** (HW02.pdf) - Project requirements
3. **Current SchemaFusion Implementation** - What we have

## Core Requirements from EasyBDI Paper

### 1. **Near Real-Time Data Analytics**
- ✅ **Status**: Implemented
- **Implementation**: Trino provides distributed query execution
- **Note**: No batch ETL processes needed

### 2. **Logical Data Integration**
- ✅ **Status**: Implemented
- **Implementation**: Fusion views in Trino's memory catalog
- **Note**: No materialized global database (maintains source autonomy)

### 3. **Heterogeneous Data Sources**
- ✅ **Status**: Implemented
- **Current**: PostgreSQL, MongoDB
- **EasyBDI supports**: PostgreSQL, MongoDB, MySQL, CSV, Kafka, Redis, Google Sheets
- **Gap**: Missing CSV, Kafka, Google Sheets connectors

### 4. **Global Schema Creation**
- ⚠️ **Status**: Partially Implemented
- **Current**: Fusion views (ad-hoc, per-view)
- **EasyBDI**: Global schema with automatic matching and integration
- **Gap**: No persistent global schema model, no schema matching wizard

### 5. **Automatic Schema Matching**
- ✅ **Status**: Implemented
- **Implementation**: Levenshtein distance algorithm
- **EasyBDI**: Schema-based and instance-based matching
- **Gap**: Only schema-based matching (no instance-based)

### 6. **Star Schema Support**
- ❌ **Status**: NOT Implemented
- **EasyBDI**: Facts and dimensions (data warehouse concepts)
- **Gap**: No star schema modeling, no fact/dimension abstraction
- **Impact**: High - this is a core EasyBDI feature

### 7. **Query Interface**
- ⚠️ **Status**: Partially Implemented
- **Current**: REST API (SQL queries)
- **EasyBDI**: 
  - Drag-and-drop for non-experts ✅ (via Cube.js)
  - SQL for experts ✅ (via REST API)
- **Gap**: Cube.js UI not enabled/configured

### 8. **Distribution Transparency**
- ✅ **Status**: Implemented
- **Implementation**: Trino handles location transparency
- **EasyBDI**: Location, replication, and fragmentation transparency
- **Gap**: No explicit fragmentation transparency documentation

## Assignment Requirements (HW02.pdf)

### Architecture Components

1. **Data Sources** ✅
   - Relational and NoSQL DB ✅
   - Data streams (Kafka) ❌
   - Google Sheets ❌

2. **Distributed Query Engine** ✅
   - Trino ✅

3. **EasyBDI 2.0 Middleware** ⚠️
   - Global schema ✅ (via fusion views)
   - Global to local mapping ✅ (via Trino)
   - **Missing**: Star schema support

4. **User Interfaces**
   - SQL over global entities ✅ (REST API)
   - Cube.js for high-level analytics ✅ (integrated but UI disabled)
   - **Missing**: Enable Cube.js Playground UI

## Feature Comparison Matrix

| Feature | EasyBDI Paper | Assignment | SchemaFusion | Status |
|---------|--------------|------------|--------------|--------|
| Trino Integration | ✅ | ✅ | ✅ | ✅ Complete |
| Schema Discovery | ✅ | ✅ | ✅ | ✅ Complete |
| Schema Matching | ✅ | ✅ | ✅ | ⚠️ Schema-based only |
| Fusion Views | ✅ | ✅ | ✅ | ✅ Complete |
| Global Schema | ✅ | ✅ | ⚠️ | ⚠️ Ad-hoc views only |
| Star Schemas | ✅ | ✅ | ❌ | ❌ Missing |
| REST API | ✅ | ✅ | ✅ | ✅ Complete |
| Cube.js Integration | ✅ | ✅ | ✅ | ⚠️ UI disabled |
| Multi-source (3+) | ✅ | ✅ | ⚠️ | ⚠️ Skeleton only |
| CSV Support | ✅ | ✅ | ❌ | ❌ Missing |
| Kafka Support | ✅ | ✅ | ❌ | ❌ Missing |
| Google Sheets | ✅ | ✅ | ❌ | ❌ Missing |

## Critical Gaps to Address

### High Priority (Core Features)

1. **Star Schema Support** 🔴
   - **What**: Facts and dimensions modeling
   - **Why**: Core EasyBDI feature for data warehouse concepts
   - **Impact**: High - assignment shows star schemas
   - **Effort**: Medium-High

2. **Enable Cube.js UI** 🟡
   - **What**: Enable Cube.js Playground for drag-and-drop analytics
   - **Why**: Assignment shows Cube.js for "high level analytics"
   - **Impact**: Medium - provides user-friendly interface
   - **Effort**: Low (just enable DEV_MODE)

3. **Global Schema Management** 🟡
   - **What**: Persistent global schema model (not just ad-hoc views)
   - **Why**: EasyBDI has a global schema that persists
   - **Impact**: Medium - better aligns with EasyBDI architecture
   - **Effort**: Medium

### Medium Priority (Nice to Have)

4. **Multi-Source Fusion (3+)** 🟡
   - **What**: Support for 3+ sources in one fusion view
   - **Why**: Assignment shows multiple sources
   - **Impact**: Medium
   - **Effort**: Medium (skeleton exists)

5. **Instance-Based Matching** 🟢
   - **What**: Match schemas based on data content, not just names
   - **Why**: EasyBDI supports both schema and instance-based
   - **Impact**: Low-Medium
   - **Effort**: High

### Low Priority (Future Enhancements)

6. **Additional Data Sources** 🟢
   - CSV files
   - Kafka streams
   - Google Sheets
   - **Impact**: Low (assignment doesn't require all)
   - **Effort**: Medium per source

## Recommended Implementation Plan

### Phase 1: Core Requirements (Assignment Must-Haves)
1. ✅ Enable Cube.js UI (quick win)
2. 🔴 Implement star schema support (facts/dimensions)
3. 🟡 Complete multi-source fusion (3+ sources)

### Phase 2: EasyBDI Alignment
4. 🟡 Global schema persistence
5. 🟢 Instance-based matching (if time permits)

### Phase 3: Extensions (Optional)
6. 🟢 Additional data sources
7. 🟢 Advanced features

## What We Have vs What We Need

### ✅ Already Implemented (Good!)
- Trino integration
- Schema discovery
- Schema matching (schema-based)
- Fusion views (2 sources)
- REST API
- Cube.js backend integration
- Docker Compose setup
- Production-ready features (monitoring, caching, etc.)

### 🔴 Critical Missing Features
- **Star schema support** (facts/dimensions)
- **Cube.js UI enabled** (for drag-and-drop)

### ⚠️ Partially Implemented
- Global schema (ad-hoc views vs persistent model)
- Multi-source fusion (skeleton exists)

## Conclusion

**Current Status**: ~70% complete for core assignment requirements

**Main Gaps**:
1. Star schema modeling (facts/dimensions) - **CRITICAL**
2. Cube.js UI not enabled - **EASY FIX**
3. Global schema persistence - **NICE TO HAVE**

**Recommendation**: Focus on star schema support as the main missing piece. Cube.js UI can be enabled quickly. Multi-source fusion skeleton exists and can be completed.

