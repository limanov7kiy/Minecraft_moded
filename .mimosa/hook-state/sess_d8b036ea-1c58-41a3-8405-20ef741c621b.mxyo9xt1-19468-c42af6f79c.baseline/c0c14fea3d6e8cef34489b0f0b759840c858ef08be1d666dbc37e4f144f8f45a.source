// The Shooting Star (баланс, решение владельца 02.12): пульт Stellar Remote не крафтится —
// только выдача администратором (/give shooting_star_demo:stellar_remote). Удаляем оба рецепта:
// прямой (незерит + труба + редстоун + око) и через Stellar Core (у нас мод-компаньон mrityu_demo
// не установлен, активен прямой). Навыки пульта от этого не зависят — пульт выдаётся готовым.
ServerEvents.recipes((event) => {
  event.remove({ output: 'shooting_star_demo:stellar_remote' });
});
