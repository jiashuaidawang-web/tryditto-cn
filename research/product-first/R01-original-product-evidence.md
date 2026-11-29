# R01 原版产品事实与证据库
状态：阶段性归档，非全量验收。基线 2b845abc85822cd33fe3df51556ad49a610dfa5e。
## 来源
历史截图 1–76（四批20/20/20/16），仓库 docs/ditto截图.zip.aa–ad 四片；压缩包尚未解压核验。当前非学生实测 2026-11-29：../tryditto-original/reports/01-card-catalog.json、02-all-options.json、03-branch-graph.json、04-flow-records.json、05-multi-select-experiments.json、06-coverage-matrix.csv、07-unverified-branches.md、08-product-research-report.md。历史 docs/research/ 下的入驻及深度信息实录作为补充，版本不得混合。截图索引为历史聊天整理，尚未逐文件复核。
## 截图索引
1首页；2加载；3姓名；4–5性别；6–7约会对象；8–9生日；10年龄；11–15地点交通；16–18族裔及偏好；19–21身高及偏好；22–23兴趣；24/32游戏；25烹饪；26音乐；27旅行；28阅读；29健身；30影视；31艺术；33–35照片；36–40验证；41偏好过渡；42–43关系目标；44–46匹配节奏；47职业；48–51预算；52来源；53–54雷区；55学历；56–57学历要求；58–59政治及重要性；60–61宗教及重要性；62–63公开介绍；64–65教练；66–69邮箱与验证；70首页；71资料管理；72 Deep Info/Ideal Look；73 Blocklist；74等待；75邀请；76菜单。
## 当前实测路径
name→gender→expectedGender→birthday→expectedAgeRange→location→ethnicity→expectedEthnicity→expectedPosition→position→height→heightRange→hobbies→cookingVibe→cookingFavoritePart→musicTime→musicExperience→photos→preferencesIntro→relationshipLooking→matchingStyle→occupation→firstDateBudget→hearAbout→dealbreakers→educationLevel→educationImportance→politics→politicsImportance→religion→religionImportance→firstMessage→datingHelp→home/age-gate。会话开始前非学生及邮箱已验证；不是从零注册。29→31→35→34 步，33/34 Next 离开 onboarding，未知第34步；未验证 iMessage。不能说未提交。照片由用户通过，未保留隐私截图。
## 可验证交互
Everyone 与具体目标互斥；No Preference 与具体族裔互斥；Prefer not to say 与角色具体选项互斥；兴趣最多5，Cooking/Music 各增加两张，自定义 Birdwatching 未增加；关系五项可同时选；教练七选五；身高不在意直接前进；生日错误不前进，未成年确认未接受，首页18+。宗教最新实测单选式切换，历史行为不同待复核。交通 Walk/Transit/Drive 10–120分钟。年龄可达18–50，滑块交叉未验证。照片至少2，历史六槽、当前可见4个已有位置非容量证明。
## 版本变化
历史烹饪菜系→当前参与方式+动机；音乐流派→参与方式+体验。历史学历具体要求→当前至少自身学历的重要性。六个其余兴趣新版未打开；历史存在类别选项并不证明新版保留。历史学生资料有记录但最新未实测。不能据此冻结完整分支。
## 隐私及缺口
Private 仅匹配，birthday 仅年龄展示，firstMessage 对匹配者可见；其他未标锁不等于公开授权。学生、其他性别组合、角色隐藏、兴趣追问上限、照片操作、真实反馈、实际内部算法未确认。禁止复制个人证件、邮箱、人脸材料到研究文档。原始报告为事实主源，本文件不替代其逐项记录。