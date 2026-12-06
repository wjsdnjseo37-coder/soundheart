/* 사운드하트 — 콘텐츠 데이터 (전연령 건전 ASMR·오디오툰) */
window.SH_DATA = (() => {
  const GENRES = [
    { id: 'healing', name: '힐링 ASMR', icon: '🌧', desc: '잠들기 전, 마음을 가라앉히는 소리' },
    { id: 'fantasy', name: '판타지', icon: '✨', desc: '상상 속 세계로 떠나는 이야기' },
    { id: 'romance', name: '로맨스', icon: '💌', desc: '설레는 목소리로 듣는 사랑 이야기' },
    { id: 'mystery', name: '미스터리', icon: '🔍', desc: '밤에 듣기 좋은 잔잔한 추리' },
    { id: 'daily', name: '일상', icon: '☕', desc: '평범한 하루의 작은 순간들' },
  ];

  const CREATORS = [
    { id: 'dalbit', name: '달빛서점', avatar: 'dalbit', tagline: '비 오는 날 어울리는 책과 목소리', followers: 3892, since: '2024.03', bio: '조용한 서점을 배경으로 한 힐링 오디오툰을 만듭니다. 페이지 넘기는 소리부터 빗소리까지 직접 녹음해요.' },
    { id: 'byeolbam', name: '별밤낭독', avatar: 'byeolbam', tagline: '별이 잘 보이는 밤의 이야기', followers: 3117, since: '2024.01', bio: '잠들기 전 10분, 별과 함께 듣는 낭독 채널입니다. 판타지와 동화를 주로 읽어요.' },
    { id: 'saebyeok', name: '새벽라디오', avatar: 'saebyeok', tagline: '새벽 네 시, 당신에게 보내는 라디오', followers: 2450, since: '2023.11', bio: '매일 새벽에 짧은 라디오를 올립니다. 사연과 음악, 그리고 아주 작은 응원.' },
    { id: 'supstory', name: '숲속이야기꾼', avatar: 'supstory', tagline: '모닥불과 숲의 소리를 담은 이야기', followers: 1988, since: '2024.05', bio: '캠핑장에서 직접 녹음한 모닥불 소리와 옛이야기를 함께 들려드려요.' },
    { id: 'doseogwan', name: '도서관지기', avatar: 'doseogwan', tagline: '낮은 목소리로 읽어 주는 고전', followers: 1773, since: '2023.09', bio: '고전 소설과 시를 천천히 읽습니다. 도서관의 정적을 그대로 담았어요.' },
    { id: 'usan', name: '우산수집가', avatar: 'usan', tagline: '비 오는 도시의 짧은 로맨스', followers: 1650, since: '2024.02', bio: '비 오는 골목에서 시작되는 잔잔한 이야기를 만듭니다.' },
    { id: 'pado', name: '파도소리', avatar: 'pado', tagline: '바다가 들리는 방', followers: 1502, since: '2023.12', bio: '동해와 서해의 파도 소리를 직접 담아 잠자리 오디오를 만듭니다.' },
    { id: 'angae', name: '안개탐정', avatar: 'angae', tagline: '무섭지 않은 밤의 추리극', followers: 1288, since: '2024.06', bio: '잠들기 전 듣기 좋은, 무섭지 않은 미스터리를 들려드립니다.' },
    { id: 'goyangi', name: '고양이집사', avatar: 'goyangi', tagline: '고양이와 함께하는 느린 오후', followers: 1103, since: '2024.04', bio: '세 마리 고양이와 사는 집사의 일상을 소리로 기록합니다. 골골송 포함.' },
    { id: 'nunsaram', name: '눈사람공방', avatar: 'nunsaram', tagline: '겨울 동화를 만드는 목소리', followers: 984, since: '2023.10', bio: '겨울에 어울리는 따뜻한 동화를 만듭니다.' },
    { id: 'siyegong', name: '시간의시계공', avatar: 'siyegong', tagline: '시간을 고치는 작은 공방', followers: 812, since: '2024.07', bio: '오래된 시계를 고치며 듣는 이야기, 톡톡 치는 소리와 함께.' },
    { id: 'cheotnun', name: '첫눈', avatar: 'cheotnun', tagline: '첫눈 오는 날의 다정한 이야기', followers: 726, since: '2024.08', bio: '첫눈, 약속, 그리고 조용한 설렘을 담은 이야기를 만듭니다.' },
  ];

  const W = (o) => o;

  const WORKS = [
    W({ id:'w01', title:'비 오는 날의 작은 서점', genre:'healing', type:'음성', creator:'dalbit', cover:'rainy-bookshop', scene:'rain',
        desc:'비가 추적추적 내리는 오후, 골목 끝 작은 서점에 손님이 한 명 찾아옵니다. 창가 자리에 앉아 책장을 넘기는 소리와 함께, 서점 주인이 건네는 다정한 이야기. 오늘 하루도 수고했다는 말을 들은 기분이 드는 오디오툰입니다.',
        tags:['빗소리','서점','힐링','잠자리','책'], views:128420, likes:2840, dur:196, price:10, createdAt:'2026-12-04', badge:'NEW' }),
    W({ id:'w02', title:'별을 심는 정원사', genre:'fantasy', type:'애니', creator:'byeolbam', cover:'star-gardener', scene:'forest',
        desc:'마을 사람들은 그를 별 심는 정원사라고 부릅니다. 밤마다 하늘에서 떨어진 별을 정원에 심으면, 아침이면 작은 등불이 피어납니다. 잠들기 전 듣는 아주 느린 판타지.',
        tags:['판타지','별','정원','동화','잠'], views:96310, likes:2130, dur:231, price:10, createdAt:'2026-12-03', badge:'NEW' }),
    W({ id:'w03', title:'새벽 네 시의 라디오', genre:'daily', type:'음성', creator:'saebyeok', cover:'dawn-radio', scene:'night',
        desc:'누군가는 잠들고 누군가는 이제 일어나는 시간. 새벽 네 시에만 열리는 작은 라디오 방송국에서 오늘의 사연을 읽어 드립니다.',
        tags:['라디오','새벽','일상','사연','위로'], views:87540, likes:1920, dur:184, price:10, createdAt:'2026-12-02' }),
    W({ id:'w04', title:'모닥불 옆에서 듣는 옛이야기', genre:'healing', type:'음성', creator:'supstory', cover:'campfire-stories', scene:'fire',
        desc:'장작이 타는 소리, 가끔 터지는 불똥, 그리고 아주 낮은 목소리로 들려주는 옛이야기. 캠핑장에서 직접 녹음해 그 온도까지 담았습니다.',
        tags:['모닥불','캠핑','옛이야기','ASMR','불멍'], views:154900, likes:3620, dur:214, price:5, createdAt:'2026-11-30' }),
    W({ id:'w05', title:'달빛 아래 도서관', genre:'fantasy', type:'애니', creator:'doseogwan', cover:'moonlit-library', scene:'library',
        desc:'자정이 지나면 도서관의 책들이 스스로 이야기를 시작합니다. 오늘 밤 열린 책은 한 소녀가 달에 다녀온 기록이었습니다.',
        tags:['도서관','달','판타지','책','고요'], views:63280, likes:1410, dur:242, price:10, createdAt:'2026-11-29' }),
    W({ id:'w06', title:'너의 우산이 되어 줄게', genre:'romance', type:'음성', creator:'usan', cover:'umbrella-promise', scene:'rain',
        desc:'비를 피하던 두 사람이 한 우산 아래에서 걷게 됩니다. 짧은 골목을 지나는 동안 오간 대화, 그리고 다음 날 우산을 돌려받으러 온 사람.',
        tags:['로맨스','우산','비','설렘','골목'], views:112480, likes:3120, dur:208, price:10, createdAt:'2026-11-28' }),
    W({ id:'w07', title:'바다가 들리는 방', genre:'healing', type:'음성', creator:'pado', cover:'room-by-the-sea', scene:'ocean',
        desc:'창문을 열면 파도 소리가 들리는 바닷가 방. 이사를 온 첫날 밤, 낯선 방에서 듣는 파도 소리가 천천히 잠을 청합니다.',
        tags:['바다','파도','잠자리','힐링','백색소음'], views:201380, likes:4580, dur:268, price:5, createdAt:'2026-11-27' }),
    W({ id:'w08', title:'사라진 편지의 비밀', genre:'mystery', type:'음성', creator:'angae', cover:'missing-letter', scene:'city',
        desc:'매주 금요일 만 년 편지가 줍니다. 그런데 어느 금요일, 편지만 사라지고 대신 사진 한 장이 남아 있었습니다. 무섭지 않은 밤의 추리극.',
        tags:['미스터리','편지','추리','도시','밤'], views:47120, likes:988, dur:226, price:10, createdAt:'2026-11-26' }),
    W({ id:'w09', title:'고양이와 함께하는 오후', genre:'daily', type:'음성', creator:'goyangi', cover:'cat-afternoon', scene:'room',
        desc:'창가에서 볕을 쬐는 고양이, 끓는 주전자 소리, 낮잠 자리를 고르는 골골송. 아무 일도 일어나지 않는 오후를 기록했습니다.',
        tags:['고양이','일상','골골송','오후','휴식'], views:99340, likes:2670, dur:173, price:0, createdAt:'2026-11-25' }),
    W({ id:'w10', title:'겨울 숲의 눈사람', genre:'fantasy', type:'애니', creator:'nunsaram', cover:'winter-snowman', scene:'snow',
        desc:'눈이 그친 아침, 아이가 만든 눈사람이 말을 걸어옵니다. 내일이면 녹아버릴 눈사람과 아이가 나눈 약속.',
        tags:['겨울','눈','동화','판타지','약속'], views:58920, likes:1550, dur:199, price:5, createdAt:'2026-11-24' }),
    W({ id:'w11', title:'시간을 걷는 시계공', genre:'fantasy', type:'음성', creator:'siyegong', cover:'clockmaker', scene:'library',
        desc:'골목 가장 구석의 시계 방. 오래된 시계를 맡기러 오는 손님들마다 사연이 하나씩 있습니다. 톡톡 치는 소리와 함께 이어지는 다섯 개의 이야기.',
        tags:['판타지','시계','공방','시간','이야기'], views:71460, likes:1690, dur:254, price:10, createdAt:'2026-11-22' }),
    W({ id:'w12', title:'첫눈 오는 날의 약속', genre:'romance', type:'음성', creator:'cheotnun', cover:'first-snow', scene:'snow',
        desc:'십 년 전 첫눈에 한 약속을 기억하는 사람과, 기억하지 못하는 척하는 사람. 눈이 오면 만나기로 한 그 자리.',
        tags:['첫눈','로맨스','약속','겨울','재회'], views:84510, likes:2210, dur:216, price:10, createdAt:'2026-11-20' }),
    W({ id:'w13', title:'심야 편의점 손님', genre:'daily', type:'음성', creator:'saebyeok', cover:'midnight-store', scene:'city',
        desc:'새벽 두 시 편의점. 컵라면을 고르는 사람, 택시를 기다리는 사람, 그리고 그들을 지켜보는 점원. 유리창 너머로 비가 내립니다.',
        tags:['편의점','새벽','일상','비','도시'], views:67930, likes:1440, dur:188, price:5, createdAt:'2026-11-18' }),
    W({ id:'w14', title:'잠 못 드는 밤을 위한 이야기', genre:'healing', type:'음성', creator:'byeolbam', cover:'sleepless-night', scene:'night',
        desc:'잠이 오지 않는 밤에 틀어두는 30분. 별자리 이야기를 아주 천천히, 중간중간 멈추며 읽어 드립니다.',
        tags:['수면','별자리','잠자리','낭독','힐링'], views:243760, likes:6120, dur:312, price:5, createdAt:'2026-11-16' }),
    W({ id:'w15', title:'안개 낀 항구의 목격자', genre:'mystery', type:'애니', creator:'angae', cover:'foggy-harbor', scene:'ocean',
        desc:'안개가 짙은 새벽 항구에서 한 척의 배가 조용히 떠납니다. 그 배를 본 사람은 등대지기 한 명뿐이었습니다.',
        tags:['미스터리','항구','안개','추리','새벽'], views:39880, likes:820, dur:236, price:10, createdAt:'2026-11-14' }),
    W({ id:'w16', title:'구름 위 우체국', genre:'fantasy', type:'애니', creator:'byeolbam', cover:'cloud-post-office', scene:'forest',
        desc:'하늘에 뜬 우체국에서는 땅에 사는 사람들의 마음을 편지로 배달합니다. 오늘 도착한 편지는 아직 전하지 못한 한마디.',
        tags:['판타지','구름','편지','따뜻함','동화'], views:52140, likes:1330, dur:204, price:5, createdAt:'2026-11-12' }),
    W({ id:'w17', title:'책갈피 속 편지', genre:'romance', type:'음성', creator:'dalbit', cover:'bookmark-letter', scene:'rain',
        desc:'중고 서점에서 산 책 사이에서 십 년 전 편지가 나왔습니다. 편지의 주인을 찾아 나선 조용한 하루.',
        tags:['로맨스','편지','서점','책갈피','오래된'], views:78920, likes:2080, dur:212, price:10, createdAt:'2026-11-10' }),
    W({ id:'w18', title:'숲의 소리를 녹음하는 사람', genre:'healing', type:'음성', creator:'supstory', cover:'forest-recorder', scene:'forest',
        desc:'새벽 숲에 마이크를 세우고 네 시간을 기다렸습니다. 바람, 새, 멀리서 들리는 물소리. 아무것도 하지 않은 시간의 기록.',
        tags:['숲','새소리','녹음','자연','ASMR'], views:132840, likes:3290, dur:288, price:5, createdAt:'2026-11-08' }),
    W({ id:'w19', title:'오래된 카메라의 마지막 사진', genre:'mystery', type:'음성', creator:'angae', cover:'old-camera', scene:'city',
        desc:'벼룩시장에서 산 필름 카메라에 아직 현상되지 않은 필름 한 통이 남아 있었습니다. 현상소에서 돌아온 사진 속에는 낯선 골목이 찍혀 있었습니다.',
        tags:['미스터리','카메라','사진','필름','골목'], views:35620, likes:740, dur:222, price:10, createdAt:'2026-11-06' }),
    W({ id:'w20', title:'할머니의 된장찌개 레시피', genre:'daily', type:'음성', creator:'goyangi', cover:'grandma-recipe', scene:'room',
        desc:'끓는 냄비 소리, 도마 위에서 다져지는 소리. 할머니가 알려준 레시피에는 분량 대신 "적당히"라는 말이 많았습니다.',
        tags:['요리','할머니','일상','부엌','따뜻함'], views:64210, likes:1830, dur:178, price:0, createdAt:'2026-11-04' }),
    W({ id:'w21', title:'은하수를 달리는 기차', genre:'fantasy', type:'애니', creator:'byeolbam', cover:'galaxy-train', scene:'night',
        desc:'자정에만 오는 기차를 타면 은하수를 가로질러 갈 수 있습니다. 창밖으로 별이 흐르고, 차장이 조용히 티켓을 확인합니다.',
        tags:['판타지','기차','은하수','밤','여행'], views:167320, likes:4120, dur:246, price:10, createdAt:'2026-11-02' }),
    W({ id:'w22', title:'봄비가 그친 뒤', genre:'romance', type:'음성', creator:'usan', cover:'after-spring-rain', scene:'rain',
        desc:'봄비가 그친 저녁, 젖은 골목에 비치는 가로등. 우연히 같은 길을 걷던 두 사람이 나눈 아주 짧은 대화.',
        tags:['로맨스','봄비','골목','저녁','설렘'], views:59930, likes:1620, dur:192, price:5, createdAt:'2026-10-30' }),
    W({ id:'w23', title:'도시의 새벽 산책', genre:'daily', type:'음성', creator:'saebyeok', cover:'city-dawn-walk', scene:'city',
        desc:'잠이 깬 새벽, 아무도 없는 거리를 걷습니다. 신호등 소리, 청소차 소리, 첫 지하철이 지나가는 소리.',
        tags:['산책','새벽','도시','일상','고요'], views:48170, likes:1120, dur:206, price:5, createdAt:'2026-10-28' }),
    W({ id:'w24', title:'작은 마녀의 약초 가게', genre:'fantasy', type:'애니', creator:'supstory', cover:'herb-witch', scene:'forest',
        desc:'숲 입구의 작은 약초 가게에는 잠 못 드는 사람, 마음이 무거운 사람이 찾아옵니다. 마녀가 건네는 건 약초차 한 잔과 짧은 이야기.',
        tags:['판타지','마녀','약초','숲','힐링'], views:91240, likes:2050, dur:228, price:10, createdAt:'2026-10-25' }),
  ];

  // 공용 낭독 스크립트 (작품별 분위기에 맞춘 6줄)
  const SCRIPT_LIB = {
    healing: [
      '천천히 숨을 고르세요. 지금부터 아주 작은 소리 하나하나를 함께 들어볼 거예요.',
      '바깥에서는 비가 내리고 있고, 창가에는 따뜻한 물 한 잔이 놓여 있습니다.',
      '어깨에 힘을 풀고, 발끝부터 천천히 몸의 감각을 살펴보세요.',
      '지금 이 순간만큼은 아무것도 해내지 않아도 괜찮습니다.',
      '소리는 그대로 흐르고, 당신은 그저 그 소리에 기대어 있으면 됩니다.',
      '오늘 하루도 정말 수고 많았어요. 편안한 밤 되세요.',
    ],
    fantasy: [
      '아주 먼 곳에, 지도에는 나오지 않는 작은 마을이 하나 있었습니다.',
      '마을 사람들은 그곳에서 잊혀진 이야기를 주워 모아 밤마다 하나씩 꺼내 놓았지요.',
      '오늘 꺼내 놓은 이야기는 별과 약속에 관한 것이었습니다.',
      '그 이야기를 듣던 아이는 조용히 눈을 감고, 자기만의 소원을 하나 떠올렸습니다.',
      '이야기는 아직 끝나지 않았습니다. 내일 밤에도 이어질 테니까요.',
      '당신의 밤에도 작은 마법이 내려앉기를 바라며.',
    ],
    romance: [
      '그날은 유난히 비가 많이 내렸습니다. 우산을 챙기지 못한 채 골목에 서 있었지요.',
      '그때 누군가 조용히 우산을 내밀었습니다. 아무 말 없이, 그저 옆으로 걸어오면서요.',
      '두 사람은 짧은 골목을 함께 걸었습니다. 발소리만 들리는 조용한 길이었습니다.',
      '헤어지기 전, 한 사람이 아주 작게 말했습니다. 다음에 또 비가 오면, 그때도.',
      '그리고 정말 다음에 비가 왔을 때, 그 자리에 다시 서 있었습니다.',
      '어떤 약속은 말하지 않아도 오래 남습니다.',
    ],
    mystery: [
      '그 일은 아주 조용한 골목에서 시작되었습니다. 아무도 주목하지 않았던 작은 변화였죠.',
      '첫 번째 단서는 편지 한 장이었습니다. 주소도 이름도 없이, 우표만 붙어 있었습니다.',
      '단서를 따라가다 보면 이상하게도 마음이 차분해집니다. 무서운 이야기는 아니니까요.',
      '마지막 장소에 도착했을 때, 그곳에는 오래전 누군가 남긴 작은 흔적이 있었습니다.',
      '진실은 늘 조용히, 아주 가까운 곳에 있었습니다.',
      '오늘 밤은 이 이야기와 함께 편안히 잠드세요.',
    ],
    daily: [
      '오늘은 특별한 일이 없는 하루였습니다. 그래서 더 기록해 두고 싶은 하루였어요.',
      '주전자가 끓고, 창밖에서는 아이들이 지나가고, 어딘가에서 문이 닫히는 소리가 납니다.',
      '평범한 소리들은 생각보다 오래 마음에 남습니다.',
      '잠깐 멈춰서 오늘 들은 소리를 하나 떠올려 보세요.',
      '아마도 그것이 오늘의 가장 좋은 장면이었을지도 모릅니다.',
      '내일도 그런 하루였으면 좋겠습니다.',
    ],
  };

  const SCENE_LABEL = {
    rain: '빗소리 · 카페', cafe: '카페 백색소음', fire: '모닥불', forest: '숲 · 새소리',
    ocean: '파도', night: '밤 · 별', library: '도서관', snow: '눈 내리는 소리',
    city: '도시 새벽', aurora: '은하수', garden: '정원', room: '방 안 · 난로',
  };

  const EP_TITLES = ['첫 번째 밤', '두 번째 밤', '세 번째 밤', '네 번째 밤', '다섯 번째 밤', '마지막 밤'];

  // 회차: 1화 무료, 2화부터 가격
  WORKS.forEach((w, i) => {
    const n = w.id === 'w14' ? 8 : 3 + (i % 4);
    w.episodes = Array.from({ length: n }, (_, k) => ({
      n: k + 1,
      title: `${k + 1}화 · ${EP_TITLES[Math.min(k, EP_TITLES.length - 1)]}`,
      dur: Math.round(w.dur * (0.7 + ((k * 37) % 40) / 100)),
      price: k === 0 ? 0 : w.price,
    }));
    w.script = SCRIPT_LIB[w.genre].map((text, k, arr) => ({
      at: Math.round((k / arr.length) * w.dur),
      text,
    }));
    w.sceneLabel = SCENE_LABEL[w.scene] || '앰비언트';
  });

  const SHORTS = [
    { id:'s01', title:'창가에 내리는 비, 30초', creator:'dalbit', work:'w01', art:'s01', dur:30, views:102682 },
    { id:'s02', title:'밤 드라이브 라디오', creator:'saebyeok', work:'w03', art:'s02', dur:28, views:95241 },
    { id:'s03', title:'장작 타는 소리만', creator:'supstory', work:'w04', art:'s03', dur:31, views:201046 },
    { id:'s04', title:'새벽 숲의 새소리', creator:'supstory', work:'w18', art:'s04', dur:27, views:52945 },
    { id:'s05', title:'파도 소리에 잠들기', creator:'pado', work:'w07', art:'s05', dur:29, views:162308 },
    { id:'s06', title:'책장 넘기는 소리', creator:'doseogwan', work:'w05', art:'s06', dur:24, views:60936 },
    { id:'s07', title:'첫눈 오는 밤', creator:'cheotnun', work:'w12', art:'s07', dur:26, views:73450 },
    { id:'s08', title:'은하수 기차 안내방송', creator:'byeolbam', work:'w21', art:'s08', dur:32, views:118720 },
    { id:'s09', title:'아침 카페의 첫 손님', creator:'dalbit', work:'w17', art:'s09', dur:25, views:41220 },
    { id:'s10', title:'별자리 이야기 한 조각', creator:'byeolbam', work:'w14', art:'s10', dur:33, views:88930 },
    { id:'s11', title:'정원에 부는 바람', creator:'cheotnun', work:'w02', art:'s11', dur:23, views:28760 },
    { id:'s12', title:'따뜻한 방의 밤', creator:'goyangi', work:'w09', art:'s12', dur:28, views:66940 },
  ];

  const NOTICES = [
    { id:1, title:'쇼츠 카테고리 신규 오픈 안내', date:'2026.12.03', isNew:true, body:'안녕하세요, 사운드하트입니다.\n\n짧게 듣는 세로형 오디오 클립, 쇼츠 카테고리가 새로 열렸습니다. 홈 화면의 쇼츠 섹션과 하단 메뉴에서 바로 만나 보세요.\n\n• 9:16 세로형 오디오 클립 12편 공개\n• 클릭 한 번으로 숏폼 플레이어에서 바로 재생\n• 좋아하는 클립에서 원작 오디오툰으로 이동\n\n앞으로도 잠들기 전 듣기 좋은 짧은 소리를 꾸준히 올리겠습니다.' },
    { id:2, title:'출석체크 개편 및 보너스 코인 안내', date:'2026.11.25', isNew:true, body:'매일 출석하면 30코인, 7일 연속 출석하면 100코인을 추가로 드립니다.\n\n출석은 하루에 한 번, 자정을 기준으로 초기화됩니다. 출석체크 메뉴에서 오늘의 도장을 눌러 주세요.' },
    { id:3, title:'플레이어 앱 알림 켜고 보너스 10코인 받기', date:'2026.11.18', isNew:false, body:'새 오디오가 올라오면 가장 먼저 알려드립니다. 알림을 허용해 주신 분께 10코인을 지급해 드립니다.' },
    { id:4, title:'서비스 점검 안내 (12월 10일 02:00~04:00)', date:'2026.11.12', isNew:false, body:'보다 안정적인 재생을 위해 서버 점검을 진행합니다. 점검 시간 동안 일부 작품 재생이 일시 중단될 수 있습니다. 이용에 불편을 드려 죄송합니다.' },
    { id:5, title:'전연령 서비스 운영 정책 안내', date:'2026.11.01', isNew:false, body:'사운드하트는 모든 연령이 편안하게 즐길 수 있는 건전한 ASMR·오디오툰·보이스 드라마 플랫폼입니다.\n\n선정적이거나 연령 제한이 필요한 콘텐츠는 게시하지 않으며, 모든 작품은 가족이 함께 들어도 괜찮은 내용으로 구성됩니다.' },
  ];

  /* 메인 히어로 — hearheart 모바일처럼 큰 일러스트 + 짧은 카피 + 페이지 표시 */
  const HERO = [
    { art:'hero-asmr', eyebrow:'캐릭터가 살아있는', title:'목소리로 시작하는\n오늘의 밤', desc:'처음 만나는 몰입감, 오직 사운드하트에서.', work:'w14', cta:'지금 듣기', tone:'violet' },
    { art:'hero-romance', eyebrow:'설레는 로맨스 오디오툰', title:'우산 하나에 담긴\n우리의 하루', desc:'빗소리 사이로 들리는, 아주 가까운 목소리.', work:'w06', cta:'이어 듣기', tone:'pink' },
    { art:'hero-fantasy', eyebrow:'별을 심는 판타지', title:'밤하늘에 심은\n작은 별 하나', desc:'잠들기 전 10분, 아주 느린 판타지.', work:'w02', cta:'들어 보기', tone:'night' },
  ];
  const SUB_BANNERS = [
    { art:'hero-asmr', title:'출석체크 하고 코인 받기', desc:'매일 30코인 · 7일 연속 100코인', href:'#/attendance', tag:'이벤트' },
    { art:'hero-romance', title:'오늘의 추천 크리에이터', desc:'달빛서점 · 별밤낭독 외 10명', href:'#/creators', tag:'추천' },
  ];

  /* 히어로 아래 플레이리스트 선택 버튼 */
  const PLAYLISTS = [
    { id:'sleep', label:'잠들기 전', icon:'🌙', q:'힐링' },
    { id:'commute', label:'출근길', icon:'🎧', q:'일상' },
    { id:'romance', label:'설레고 싶을 때', icon:'💌', q:'로맨스' },
    { id:'focus', label:'집중할 때', icon:'🕯', q:'ASMR' },
  ];

  /* 회원님의 실시간 리뷰 */
  const REVIEWS = [
    { user:'달빛산책자', work:'w07', stars:5, ago:'방금 전', text:'파도 소리 키우고 눈 감았더니 5분 만에 잠들었어요.', owned:true },
    { user:'밤의독서가', work:'w01', stars:5, ago:'2분 전', text:'빗소리랑 책장 넘기는 소리 조합이 진짜 최고예요.', owned:true },
    { user:'초코라떼', work:'w06', stars:4, ago:'4분 전', text:'우산 챙기는 장면에서 심장이 내려앉았습니다.', owned:true },
    { user:'새벽세시', work:'w03', stars:5, ago:'6분 전', text:'새벽 라디오는 이걸로만 들어요. 목소리가 참 좋아요.', owned:true },
    { user:'고양이집사', work:'w09', stars:5, ago:'8분 전', text:'골골송 들으려고 매일 켜는 중. 고양이도 같이 잡니다.', owned:false },
    { user:'페이지터너', work:'w05', stars:5, ago:'12분 전', text:'도서관 배경음이 너무 좋아서 소장했어요.', owned:true },
    { user:'소곤소곤', work:'w02', stars:4, ago:'15분 전', text:'별 심는 설정이 따뜻해서 몇 번이고 다시 들었어요.', owned:true },
    { user:'라디오키드', work:'w21', stars:5, ago:'20분 전', text:'은하수 기차 타고 여행 다녀온 기분이에요.', owned:false },
  ];

  /* 취향 저격 AI 추천 — 작품 + 추천 이유 */
  const AI_RECS = [
    { work:'w14', reason:'최근 잠자리 콘텐츠를 오래 들었어요', tag:'수면' },
    { work:'w16', reason:'‘판타지’ 취향과 잘 맞아요', tag:'판타지' },
    { work:'w17', reason:'서점 배경 작품을 좋아하셨죠', tag:'로맨스' },
    { work:'w18', reason:'힐링 ASMR를 자주 찾으세요', tag:'힐링' },
    { work:'w23', reason:'새벽 시간대에 많이 들으셨어요', tag:'일상' },
    { work:'w24', reason:'따뜻한 동화 분위기를 좋아하세요', tag:'동화' },
  ];

  const KEYWORDS = ['힐링','로맨스','판타지','미스터리','일상','잠자리','빗소리','고양이','별','서점','새벽','카페'];

  const byId = (id) => WORKS.find((w) => w.id === id);
  const creatorById = (id) => CREATORS.find((c) => c.id === id);
  const genreById = (id) => GENRES.find((g) => g.id === id);

  return { GENRES, WORKS, CREATORS, SHORTS, NOTICES, HERO, SUB_BANNERS, PLAYLISTS, REVIEWS, AI_RECS, KEYWORDS,
           SCENE_LABEL, byId, creatorById, genreById };
})();
